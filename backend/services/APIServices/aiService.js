import axios from "axios";

export const generateItinerary = async (promptData) => {
  try {
    // Calling your Custom Python AI Agent (J-1 to J-8)
    const response = await axios.post("http://localhost:8000/generate-itinerary", {
      preferences: promptData.preferences,
      context: {
          hotels: promptData.hotels,
          restaurants: promptData.restaurants,
          attractions: promptData.attractions
      }
    });

    return response.data;
  } catch (error) {
    console.error("AI Agent Error:", error.message);
    // Fallback or re-throw
    throw new Error("AI Agent failed to respond.");
  }
};
