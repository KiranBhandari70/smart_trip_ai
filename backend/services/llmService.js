// This service is the central Large Language Model (LLM) gateway for Smart Trip AI.
// It calls Google Gemini first and automatically falls back to Qwen and Groq cloud models if a provider
// is rate-limited, offline, or returns invalid JSON, while cleaning reasoning tags and checking for refusals.

import { GoogleGenAI } from "@google/genai";
import axios from "axios";
import { config } from "../config/env.js";

// Default system instruction telling the LLM to follow facts strictly and never invent trip details.
const DEFAULT_SYSTEM_PROMPT =
  "Follow the user instructions exactly. Do not invent trip facts. Never refuse to describe an already-generated schedule from supplied facts.";

// Deduplicates an array of model names while removing empty or non-string entries.
const uniqueModels = (models) =>
  models.filter((model, index) => typeof model === "string" && model.trim() && models.indexOf(model) === index);

// Checks whether an LLM output contains generic refusal language such as "I cannot help" or "As an AI".
export const looksLikeRefusal = (text = "") =>
  /\b(i\s+(can(?:no|'?)t|am unable to|won(?:'?t))\s+(help|provide|create|generate|plan|write)|unable to (provide|create|generate|plan)|as an ai\b)/i
    .test(String(text));

// Strips internal `<think>...</think>` chain-of-thought blocks emitted by reasoning models like Qwen3.
export const stripThinkingTags = (text = "") => {
  let cleaned = String(text ?? "")
    .replace(/<think>[\s\S]*?<\/think>/gi, "")
    .trim();
  // Handle unclosed `<think>` tags by jumping straight to the first JSON brace or code fence if present.
  if (/^\s*<think>/i.test(cleaned)) {
    const jsonStart = cleaned.indexOf("{");
    const fenceStart = cleaned.indexOf("```");
    const candidateStart = [jsonStart, fenceStart]
      .filter((idx) => idx >= 0)
      .sort((a, b) => a - b)[0];
    if (candidateStart !== undefined) {
      cleaned = cleaned.slice(candidateStart);
    }
  }
  return cleaned.trim();
};

// Attempts to parse a candidate string as a JSON object or array, returning the original string when valid or null otherwise.
const tryParseJsonObjectOrArray = (candidate) => {
  if (!candidate) return null;
  try {
    const parsed = JSON.parse(candidate);
    if (parsed !== null && typeof parsed === "object") {
      return candidate;
    }
    return null;
  } catch {
    return null;
  }
};

// Extracts a clean, parseable JSON string from raw LLM output even if wrapped in markdown fences or extra prose.
export const extractValidJsonString = (text = "") => {
  const stripped = stripThinkingTags(text);
  if (!stripped) return null;

  // First try stripping outer markdown triple-backtick fences and parsing directly.
  const unfenced = stripped
    .replace(/^```(?:json)?\s*/i, "")
    .replace(/\s*```$/i, "")
    .trim();

  const direct = tryParseJsonObjectOrArray(unfenced);
  if (direct) return direct;

  // Next look for an embedded ```json ... ``` fenced block inside surrounding explanation text.
  const fencedMatch = stripped.match(/```(?:json)?\s*([\s\S]*?)```/i);
  if (fencedMatch) {
    const fencedValid = tryParseJsonObjectOrArray(fencedMatch[1].trim());
    if (fencedValid) return fencedValid;
  }

  // Finally scan from the first `{` to find a brace-balanced JSON object while ignoring braces inside quoted strings.
  const firstBrace = unfenced.indexOf("{");
  const lastBrace = unfenced.lastIndexOf("}");
  if (firstBrace !== -1 && lastBrace > firstBrace) {
    const sliced = unfenced.slice(firstBrace, lastBrace + 1).trim();
    const slicedValid = tryParseJsonObjectOrArray(sliced);
    if (slicedValid) return slicedValid;

    let depth = 0;
    let inString = false;
    let escaped = false;
    for (let i = firstBrace; i < unfenced.length; i += 1) {
      const ch = unfenced[i];
      if (inString) {
        if (escaped) {
          escaped = false;
        } else if (ch === "\\") {
          escaped = true;
        } else if (ch === "\"") {
          inString = false;
        }
        continue;
      }
      if (ch === "\"") {
        inString = true;
      } else if (ch === "{") {
        depth += 1;
      } else if (ch === "}") {
        depth -= 1;
        if (depth === 0) {
          const balanced = unfenced.slice(firstBrace, i + 1).trim();
          const balancedValid = tryParseJsonObjectOrArray(balanced);
          if (balancedValid) return balancedValid;
          break;
        }
      }
    }
  }

  return null;
};

// Normalizes flexible caller arguments (string prompt or options object) and injectable HTTP/Gemini clients for testing.
const normalizeCallArgs = (promptOrOptions, options = {}, deps = {}) => {
  let opts;
  let prompt;
  if (promptOrOptions && typeof promptOrOptions === "object" && !Array.isArray(promptOrOptions)) {
    opts = { ...promptOrOptions, ...options };
    prompt = opts.userPrompt ?? opts.prompt ?? "";
  } else {
    opts = options && typeof options === "object" ? options : {};
    prompt = promptOrOptions ?? "";
  }

  return {
    prompt: String(prompt),
    json: Boolean(opts.json),
    systemPrompt: typeof opts.systemPrompt === "string" && opts.systemPrompt.trim() ? opts.systemPrompt.trim() : null,
    temperature: opts.temperature,
    maxOutputTokens: opts.maxOutputTokens,
    timeoutMs: Number.isFinite(opts.timeoutMs) ? opts.timeoutMs : 20000,
    geminiClientFactory:
      deps.geminiClientFactory ||
      opts.geminiClientFactory ||
      ((apiKey) => new GoogleGenAI({ apiKey })),
    httpPost: deps.httpPost || opts.httpPost || axios.post,
  };
};

// Validates raw LLM output by stripping `<think>` tags, rejecting empty/refused replies, and verifying JSON format when requested.
const validateModelText = (rawText, json) => {
  const cleaned = stripThinkingTags(rawText);
  if (!cleaned || looksLikeRefusal(cleaned)) {
    return { ok: false, reason: "returned an empty or refused answer." };
  }
  if (json) {
    const validJson = extractValidJsonString(cleaned);
    if (!validJson) {
      return { ok: false, reason: "returned invalid JSON." };
    }
    return { ok: true, text: validJson };
  }
  return { ok: true, text: cleaned };
};

// Calls an OpenAI-compatible chat completions API (used for both Qwen DashScope and Groq) across a list of fallback models.
const callOpenAiCompatibleProvider = async ({
  provider,
  endpoint,
  apiKey,
  models,
  prompt,
  systemPrompt,
  json,
  temperature,
  maxOutputTokens,
  timeoutMs,
  httpPost,
  failures,
}) => {
  const effectiveSystemPrompt = systemPrompt || DEFAULT_SYSTEM_PROMPT;
  // Try each candidate model in order until one returns a valid, non-refused response.
  for (const model of models) {
    const baseBody = {
      model,
      messages: [
        { role: "system", content: effectiveSystemPrompt },
        { role: "user", content: prompt },
      ],
      temperature: Number.isFinite(temperature) ? temperature : 0.3,
      ...(Number.isFinite(maxOutputTokens) ? { max_tokens: maxOutputTokens } : {}),
    };

    const requestOptions = {
      timeout: timeoutMs,
      headers: {
        Authorization: `Bearer ${apiKey}`,
        "Content-Type": "application/json",
      },
    };

    // Helper to send the HTTP request with or without strict `json_object` response formatting.
    const attemptRequest = async (includeResponseFormat) => {
      const payload = {
        ...baseBody,
        ...(includeResponseFormat ? { response_format: { type: "json_object" } } : {}),
      };
      const response = await httpPost(endpoint, payload, requestOptions);
      const rawText = response?.data?.choices?.[0]?.message?.content;
      const checked = validateModelText(rawText, json);
      if (checked.ok) {
        return { text: checked.text, provider, model };
      }
      failures.push(`${model} ${checked.reason}`);
      return null;
    };

    try {
      const result = await attemptRequest(json);
      if (result) return result;
    } catch (error) {
      // Some Qwen models reject `response_format: json_object` with HTTP 400, so retry once without that flag.
      const status = error?.response?.status;
      if (json && status === 400 && /^qwen/i.test(model)) {
        try {
          const retryResult = await attemptRequest(false);
          if (retryResult) return retryResult;
          continue;
        } catch {
          failures.push(`${model} is unavailable.`);
          continue;
        }
      }
      failures.push(`${model} is unavailable.`);
    }
  }
  return null;
};

// Runs a prompt through Gemini -> Qwen -> Groq fallback chains and returns `{ text, provider, model }` from the first working model.
export const generateAssistantResult = async (promptOrOptions, options = {}, deps = {}) => {
  const {
    prompt,
    json,
    systemPrompt,
    temperature,
    maxOutputTokens,
    timeoutMs,
    geminiClientFactory,
    httpPost,
  } = normalizeCallArgs(promptOrOptions, options, deps);

  const failures = [];

  // Tier 1: Try configured Google Gemini models first when GEMINI_API_KEY is available.
  if (config.geminiApiKey) {
    const geminiModels = uniqueModels([
      config.geminiModel,
      "gemini-2.5-flash",
      "gemini-2.0-flash",
    ]);
    const client = geminiClientFactory(config.geminiApiKey);
    const geminiConfig = {};
    if (json) geminiConfig.responseMimeType = "application/json";
    if (systemPrompt) geminiConfig.systemInstruction = systemPrompt;
    if (Number.isFinite(temperature)) geminiConfig.temperature = temperature;
    if (Number.isFinite(maxOutputTokens)) geminiConfig.maxOutputTokens = maxOutputTokens;

    for (const model of geminiModels) {
      try {
        const response = await client.models.generateContent({
          model,
          contents: [{ role: "user", parts: [{ text: prompt }] }],
          ...(Object.keys(geminiConfig).length ? { config: geminiConfig } : {}),
        });
        const rawText = typeof response?.text === "function" ? response.text() : response?.text;
        const checked = validateModelText(rawText, json);
        if (checked.ok) {
          return { text: checked.text, provider: "gemini", model };
        }
        failures.push(`${model} ${checked.reason}`);
      } catch {
        failures.push(`${model} is unavailable.`);
      }
    }
  }

  // Tier 2: Fall back to Qwen models via Alibaba DashScope's OpenAI-compatible endpoint if configured.
  if (config.qwenApiKey) {
    const qwenModels = uniqueModels([
      config.qwenModel,
      "qwen-plus",
      "qwen-turbo",
    ]);
    const qwenEndpoint =
      config.qwenBaseUrl || "https://dashscope-intl.aliyuncs.com/compatible-mode/v1/chat/completions";
    const qwenResult = await callOpenAiCompatibleProvider({
      provider: "qwen",
      endpoint: qwenEndpoint,
      apiKey: config.qwenApiKey,
      models: qwenModels,
      prompt,
      systemPrompt,
      json,
      temperature,
      maxOutputTokens,
      timeoutMs,
      httpPost,
      failures,
    });
    if (qwenResult) return qwenResult;
  }

  // Tier 3: Fall back to fast Groq-hosted open-weights models (Qwen3, GPT-OSS, Llama 3) if configured.
  if (config.groqApiKey) {
    const groqModels = uniqueModels([
      config.groqModel,
      "qwen/qwen3-32b",
      "openai/gpt-oss-20b",
      "llama-3.3-70b-versatile",
      "llama-3.1-8b-instant",
    ]);
    const groqResult = await callOpenAiCompatibleProvider({
      provider: "groq",
      endpoint: "https://api.groq.com/openai/v1/chat/completions",
      apiKey: config.groqApiKey,
      models: groqModels,
      prompt,
      systemPrompt,
      json,
      temperature,
      maxOutputTokens,
      timeoutMs,
      httpPost,
      failures,
    });
    if (groqResult) return groqResult;
  }

  // Throw a combined diagnostic error if every configured LLM provider failed or none was configured.
  throw new Error(failures.join(" ") || "No assistant model is configured.");
};

// Convenience wrapper around generateAssistantResult that returns only the generated text string.
export const generateAssistantText = async (promptOrOptions, options = {}, deps = {}) => {
  const result = await generateAssistantResult(promptOrOptions, options, deps);
  return result.text;
};
