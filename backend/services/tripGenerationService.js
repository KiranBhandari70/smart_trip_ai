import { generateTrip } from "./tripService.js";

/**
 * Generate itinerary using Smart Trip AI
 */
export const generateItinerary = async (preferences) => {
  return await generateTrip({
    destination: preferences.destination,

    budget: preferences.budget?.amount,

    currency: preferences.budget?.currency,

    days: preferences.duration?.value,

    durationUnit: preferences.duration?.unit,

    travelDates: preferences.travelDates,

    travelers: preferences.travelers,

    travelType: preferences.travelType,

    accommodation: preferences.accommodation,

    interests: preferences.interests || [],
  });
};