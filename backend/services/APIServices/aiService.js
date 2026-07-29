import axios from "axios";

export const generateItinerary = async (payload) => {
  try {
    // Calling your Custom Python AI Agent (J-1 to J-8)
    const response = await axios.post("http://localhost:8000/generate-itinerary", payload);

    return response.data;
  } catch (error) {
    console.error("AI Agent Error:", error.response?.data || error.message);
    throw new Error("AI Agent failed to respond.");
  }
};

