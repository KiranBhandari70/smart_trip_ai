import { generateTrip } from "./tripservice.js";

/**
 * Generate itinerary using the Smart Trip AI engine
 */
export const generateItinerary = async (preferences) => {
  return await generateTrip({
    destination: preferences.destination,
    budget: preferences.budget,
    days: preferences.duration,
    travelType: preferences.travelType,
    interests: preferences.interests,
  });
};