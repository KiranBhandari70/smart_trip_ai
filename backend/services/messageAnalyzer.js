import { GoogleGenAI } from "@google/genai";
import { config } from "../config/env.js";

const client = new GoogleGenAI({ apiKey: config.geminiApiKey });

/**
 * AI-Agent Module: Message Analyzer
 * Extract travel parameters from the user message without making assumptions.
 */
export const analyzeMessage = async (userInput, currentPreferences) => {
  const prompt = `
    You are the "NLU Brain" for Smart Trip AI.
    Extract travel parameters from the user message and merge with memory.

    CRITICAL RULES:
    1. DO NOT assume, invent, or default values. If a detail is missing from the USER MESSAGE, set it to null (unless it exists in memory).
    2. Do NOT guess the duration (e.g., don't assume 7 days if not mentioned).
    3. Do NOT guess the number of people.
    4. Infer travelType ONLY from specific keywords (e.g., "husband" -> Couple, "kids" -> Family).

    USER MESSAGE: "${userInput}"
    EXISTING MEMORY: ${JSON.stringify(currentPreferences)}

    RETURN ONLY JSON:
    {
      "preferences": {
         "destination": String or null,
         "budget": { "amount": Number or null, "currency": "NPR" },
         "duration": { "value": Number or null, "unit": "days" },
         "travelers": Number or null,
         "travelType": String or null,
         "interests": String[]
      },
      "isGeneralQuestion": Boolean,
      "questionTopic": String or null,
      "userIntent": "planning" | "questioning" | "greeting" | "updating"
    }
  `;

  try {
    const result = await client.models.generateContent({
      model: "gemini-3-flash-preview",
      contents: [{ role: 'user', parts: [{ text: prompt }] }]
    });

    const text = result.text || "";
    const start = text.indexOf('{');
    const end = text.lastIndexOf('}');

    if (start === -1 || end === -1) {
      throw new Error("AI returned invalid JSON structure");
    }

    return JSON.parse(text.substring(start, end + 1));

  } catch (error) {
    if (error.message && error.message.includes('429')) {
      console.warn("⚠️ Gemini Rate Limit reached.");
    } else {
      console.error("NLU Error:", error.message);
    }

    return {
      preferences: currentPreferences,
      isGeneralQuestion: false,
      userIntent: "unknown"
    };
  }
};
