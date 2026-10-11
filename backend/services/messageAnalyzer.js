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
    1. DO NOT assume, invent, or default values. If a detail is missing from the USER MESSAGE, set it to null unless it exists in memory.
    2. Do NOT guess the duration.
    3. Do NOT guess the number of travelers.
    4. Infer travelType ONLY from specific keywords.
    5. Understand shorthand budget values:
       - 25K = 25000
       - 30K = 30000
       - 1.5K = 1500
    6. Unless explicitly specified otherwise, interpret the budget as NPR.
    7. Extract the user's original budget amount accurately. Do NOT modify the budget amount by adding or subtracting NPR 20,000.
    8. The NPR 20,000 flexibility is only for the later itinerary generation and budget calculation stage.

    BUDGET RULES:
    1. The user's budget is flexible by up to NPR 20,000 above or below the stated budget.
    2. Try to keep the total estimated trip cost as close as possible to the user's original budget.
    3. Recommend 2–3 suitable hotels/accommodations near the planned activities.
    4. Include hotel name and estimated price per night.
    5. Recommend 2–3 nearby restaurants relevant to the itinerary.
    6. Include restaurant name, cuisine type, and estimated cost per person/meal.
    7. Prioritize hotels and restaurants near planned destinations to reduce transportation costs.
    8. Consider accommodation, food, transportation, activities, and miscellaneous expenses when calculating the total budget.

    Detailed Daily Itinerary Rule:
    1. Generate a **detailed day-by-day itinerary covering the entire day from morning until late night**.
    2. For each day, organize the itinerary chronologically with **specific approximate times**.
    3. Include activities for **morning, late morning, afternoon, evening, dinner time, and late night** where appropriate.
    4. For each activity, provide the **activity name, estimated time/duration, location, and a brief description**.
    5. Include realistic **travel time between locations** and recommend suitable transportation methods.
    6. Include **breakfast, lunch, snacks, and dinner** with nearby restaurant recommendations where appropriate.
    7. Do not leave large unexplained gaps in the daily schedule unless the user has requested free time or relaxation.
    8. Ensure the schedule is **realistic and not overcrowded**, allowing sufficient time for travel, meals, rest, and unexpected delays.
    9. The itinerary should provide a **complete morning-to-late-night travel experience for every day**, while adapting the schedule to the destination, user's interests, trip duration, and budget.

    USER MESSAGE: "${userInput}"
    EXISTING MEMORY: ${JSON.stringify(currentPreferences)}

    RETURN ONLY JSON:
    {
      "preferences": {
         "origin": String or null,
         "destination": String or null,
         "season": String or null,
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
