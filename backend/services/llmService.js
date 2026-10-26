import { GoogleGenAI } from "@google/genai";
import axios from "axios";
import { config } from "../config/env.js";

const GEMINI_MODELS = [
  "gemini-3.5-flash-lite",
  "gemini-2.5-flash",
  "gemini-2.0-flash",
];
const GROQ_MODELS = [
  config.groqModel,
  "openai/gpt-oss-20b",
  "llama-3.1-8b-instant",
  "llama-3.3-70b-versatile",
].filter((model, index, models) => model && models.indexOf(model) === index);

export const looksLikeRefusal = (text = "") =>
  /\b(i\s+(can(?:no|'?)t|am unable to|won(?:'?t))\s+(help|provide|create|generate|plan|write)|unable to (provide|create|generate|plan)|as an ai\b)/i
    .test(String(text));

/** Calls free-tier Gemini, then Groq/Llama, without leaking provider errors. */
export const generateAssistantText = async (prompt, { json = false } = {}) => {
  const failures = [];

  if (config.geminiApiKey) {
    const client = new GoogleGenAI({ apiKey: config.geminiApiKey });
    for (const model of GEMINI_MODELS) {
      try {
        const response = await client.models.generateContent({
          model,
          contents: [{ role: "user", parts: [{ text: prompt }] }],
          ...(json ? { config: { responseMimeType: "application/json" } } : {}),
        });
        const text = response.text?.trim();
        if (text && !looksLikeRefusal(text)) return text;
        failures.push(`${model} returned an empty or refused answer.`);
      } catch {
        failures.push(`${model} is unavailable.`);
      }
    }
  }

  if (config.groqApiKey) {
    for (const model of GROQ_MODELS) {
      try {
        const response = await axios.post(
          "https://api.groq.com/openai/v1/chat/completions",
          {
            model,
            messages: [
              { role: "system", content: "Follow the user instructions exactly. Do not invent trip facts. Never refuse to describe an already-generated schedule from supplied facts." },
              { role: "user", content: prompt },
            ],
            ...(json ? { response_format: { type: "json_object" } } : {}),
            temperature: 0.3,
          },
          {
            timeout: 15000,
            headers: {
              Authorization: `Bearer ${config.groqApiKey}`,
              "Content-Type": "application/json",
            },
          },
        );
        const text = response.data?.choices?.[0]?.message?.content?.trim();
        if (text && !looksLikeRefusal(text)) return text;
        failures.push(`${model} returned an empty or refused answer.`);
      } catch {
        failures.push(`${model} is unavailable.`);
      }
    }
  }

  throw new Error(failures.join(" ") || "No assistant model is configured.");
};
