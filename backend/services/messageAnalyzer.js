import { GoogleGenAI } from "@google/genai";
import axios from "axios";
import { config } from "../config/env.js";

const client = new GoogleGenAI({ apiKey: config.geminiApiKey });

/**
 * AI-Agent Module: Message Analyzer with Groq Fallback
 * Primary: Gemini 2.0 Flash
 * Secondary: Groq (Llama 3.3 70B)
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

  // 1. Try Gemini (Primary)
  try {
    const result = await client.models.generateContent({
      model: "gemini-2.0-flash",
      contents: [{ role: 'user', parts: [{ text: prompt }] }]
    });

    const text = result.text || "";
    return extractJson(text);

  } catch (error) {
    console.warn(`⚠️ Gemini NLU Failed: ${error.message}. Attempting Groq Fallback...`);

    // 2. Try Groq (Secondary)
    if (config.groqApiKey) {
      try {
        console.log("🔄 Calling Groq for NLU Analysis...");
        const groqResponse = await axios.post(
          "https://api.groq.com/openai/v1/chat/completions",
          {
            model: "llama-3.3-70b-versatile",
            messages: [
              { role: "system", content: "You are a travel data extractor that returns ONLY valid JSON. No conversation." },
              { role: "user", content: prompt }
            ],
            response_format: { type: "json_object" },
            temperature: 0
          },
          {
            headers: {
              "Authorization": `Bearer ${config.groqApiKey}`,
              "Content-Type": "application/json"
            }
          }
        );

        const text = groqResponse.data.choices[0].message.content;
        console.log("✅ Groq Fallback NLU Successful");
        return extractJson(text);
      } catch (groqError) {
        console.error("❌ Groq Fallback NLU failed:", groqError.response?.data || groqError.message);
      }
    } else {
      console.error("❌ Groq Fallback skipped: GROQ_API_KEY is not defined in backend config");
    }

    // Fallback to current memory if both fail
    return {
      preferences: currentPreferences,
      isGeneralQuestion: false,
      userIntent: "unknown"
    };
  }
};

/**
 * Helper to clean and parse JSON from LLM output
 */
const extractJson = (text) => {
  try {
    const start = text.indexOf('{');
    const end = text.lastIndexOf('}');
    if (start === -1 || end === -1) throw new Error("No JSON found");
    return JSON.parse(text.substring(start, end + 1));
  } catch (e) {
    throw new Error("Invalid JSON structure: " + e.message);
  }
};
