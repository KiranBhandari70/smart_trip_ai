import { GoogleGenAI } from "@google/genai";
import axios from "axios";
import { config } from "../config/env.js";

const DEFAULT_SYSTEM_PROMPT =
  "Follow the user instructions exactly. Do not invent trip facts. Never refuse to describe an already-generated schedule from supplied facts.";

const uniqueModels = (models) =>
  models.filter((model, index) => typeof model === "string" && model.trim() && models.indexOf(model) === index);

export const looksLikeRefusal = (text = "") =>
  /\b(i\s+(can(?:no|'?)t|am unable to|won(?:'?t))\s+(help|provide|create|generate|plan|write)|unable to (provide|create|generate|plan)|as an ai\b)/i
    .test(String(text));

/** Strip <think>...</think> blocks (and any leading unclosed <think> before JSON) from model outputs. */
export const stripThinkingTags = (text = "") => {
  let cleaned = String(text ?? "")
    .replace(/<think>[\s\S]*?<\/think>/gi, "")
    .trim();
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

/** Extract and validate JSON from raw LLM text (handling think tags, code fences, and surrounding prose). */
export const extractValidJsonString = (text = "") => {
  const stripped = stripThinkingTags(text);
  if (!stripped) return null;

  const unfenced = stripped
    .replace(/^```(?:json)?\s*/i, "")
    .replace(/\s*```$/i, "")
    .trim();

  const direct = tryParseJsonObjectOrArray(unfenced);
  if (direct) return direct;

  const fencedMatch = stripped.match(/```(?:json)?\s*([\s\S]*?)```/i);
  if (fencedMatch) {
    const fencedValid = tryParseJsonObjectOrArray(fencedMatch[1].trim());
    if (fencedValid) return fencedValid;
  }

  const firstBrace = unfenced.indexOf("{");
  const lastBrace = unfenced.lastIndexOf("}");
  if (firstBrace !== -1 && lastBrace > firstBrace) {
    const sliced = unfenced.slice(firstBrace, lastBrace + 1).trim();
    const slicedValid = tryParseJsonObjectOrArray(sliced);
    if (slicedValid) return slicedValid;

    // Handle rare cases where trailing text after the JSON object contains a stray '}'.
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
      const status = error?.response?.status;
      if (json && status === 400 && /^qwen/i.test(model)) {
        // Some Qwen thinking endpoints reject response_format when <think> precedes JSON.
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

/**
 * Calls configured Gemini, direct Qwen, and Groq (including Qwen3-32B) models
 * without leaking provider errors or API keys, returning text + provider metadata.
 */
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

  throw new Error(failures.join(" ") || "No assistant model is configured.");
};

/** Backward-compatible text-only helper wrapping generateAssistantResult. */
export const generateAssistantText = async (promptOrOptions, options = {}, deps = {}) => {
  const result = await generateAssistantResult(promptOrOptions, options, deps);
  return result.text;
};
