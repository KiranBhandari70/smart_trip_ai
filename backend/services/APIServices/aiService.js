import { GoogleGenAI } from "@google/genai";
import { config } from "../../config/env.js";

const ai = new GoogleGenAI({
  apiKey: config.geminiApiKey,
});

export const generateItinerary = async (prompt) => {
  try {
    const response = await ai.models.generateContent({
      model: "gemini-3.6-flash",
      contents: prompt,
    });

    const text = response.text.trim();

    // Remove markdown code fences or other garbage Gemini might add
    let cleanedText = text
      .replace(/```json/g, "")
      .replace(/```/g, "")
      .replace(/\\n/g, " ")
      .trim();

    // Find the first { and last } to extract only the JSON part
    const start = cleanedText.indexOf('{');
    const end = cleanedText.lastIndexOf('}');
    if (start !== -1 && end !== -1) {
      cleanedText = cleanedText.substring(start, end + 1);
    }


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