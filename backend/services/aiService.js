import { GoogleGenAI } from "@google/genai";
import { config as env } from "../config/env.js";

const ai = new GoogleGenAI({
  apiKey: env.geminiApiKey,
});

export const generateItinerary = async (prompt) => {
  try {
    const response = await ai.models.generateContent({
      model: "gemini-3.6-flash",
      contents: prompt,
    });

    const text = response.text.trim();

    // Remove markdown code fences if Gemini adds them
    const cleanedText = text
      .replace(/```json/g, "")
      .replace(/```/g, "")
      .trim();

    try {
      return JSON.parse(cleanedText);
    } catch (parseError) {
      console.error("Failed to parse Gemini JSON:");
      console.error(cleanedText);

      return {
        rawResponse: cleanedText,
      };
    }
  } catch (error) {
    console.error("Gemini Error:");
    console.error(error);

    throw new Error("Failed to generate itinerary.");
  }
};