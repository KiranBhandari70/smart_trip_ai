import { GoogleGenAI } from "@google/genai";
import { config } from "../config/env.js";

// Initialize using the new @google/genai Client logic
const client = new GoogleGenAI({ apiKey: config.geminiApiKey });

/**
 * AI-Agent Module: Message Analyzer
 * Synchronized with the @google/genai SDK version.
 */
export const analyzeMessage = async (userInput, currentPreferences) => {
  const prompt = `
    You are the "NLU Brain" for Smart Trip AI.
    Extract travel parameters from the user message and merge with memory.

    USER MESSAGE: "${userInput}"
    EXISTING MEMORY: ${JSON.stringify(currentPreferences)}

    RETURN ONLY JSON:
    {
      "preferences": {
         "destination": String,
         "budget": { "amount": Number, "currency": "NPR" },
         "duration": { "value": Number, "unit": "days" },
         "travelers": Number,
         "travelType": String,
         "interests": String[]
      },
      "isGeneralQuestion": Boolean,
      "questionTopic": String or null,
      "userIntent": "planning" | "questioning" | "greeting" | "updating"
    }
  `;

  try {
    // New API Syntax: client.models.generateContent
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
    // Handle the common 429 error code properly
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
