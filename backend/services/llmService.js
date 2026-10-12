import { GoogleGenAI } from "@google/genai";
import axios from "axios";
import { config } from "../config/env.js";

const GEMINI_MODEL = "gemini-3.5-flash-lite";
const GROQ_MODEL = "openai/gpt-oss-20b";

/** Calls the configured free-tier Gemini model, then Groq, without leaking provider errors. */
export const generateAssistantText = async (prompt, { json = false } = {}) => {
  const failures = [];

  if (config.geminiApiKey) {
    try {
      const client = new GoogleGenAI({ apiKey: config.geminiApiKey });
      const response = await client.models.generateContent({
        model: GEMINI_MODEL,
        contents: [{ role: "user", parts: [{ text: prompt }] }],
        ...(json ? { config: { responseMimeType: "application/json" } } : {}),
      });
      const text = response.text?.trim();
      if (text) return text;
      failures.push("Gemini returned an empty answer.");
    } catch {
      failures.push("Gemini is unavailable.");
    }
  }

  if (config.groqApiKey) {
    try {
      const response = await axios.post(
        "https://api.groq.com/openai/v1/chat/completions",
        {
          model: GROQ_MODEL,
          messages: [
            { role: "system", content: "Follow the user instructions exactly. Do not invent trip facts." },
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
      if (text) return text;
      failures.push("Groq returned an empty answer.");
    } catch {
      failures.push("Groq is unavailable.");
    }
  }

  throw new Error(failures.join(" ") || "No assistant model is configured.");
};
