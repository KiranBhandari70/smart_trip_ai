import { getCityByName } from "../services/DataSetServices/cityService.js";
import { getHotelsByCity } from "../services/DataSetServices/hotelService.js";
import { getRestaurantsByCity } from "../services/DataSetServices/restaurantService.js";
import { getNearbyAttractions } from "./APIServices/osmService.js";
import { getWeather } from "./APIServices/weatherService.js";
import { buildTripPrompt } from "./promptService.js";
import { generateItinerary } from "./APIServices/aiService.js";
import { calculateBudget } from "./budgetService.js";

/**
 * Generate Smart AI Trip
 */
export const generateTrip = async (tripData) => {
  const {
    destination,
    budget,
    days,
    travelType,
    interests,
  } = tripData;

  // Find city
  const city = await getCityByName(destination);

  if (!city) {
    throw new Error("Destination not found.");
  }

  // Nearby attractions
  const attractions = await getNearbyAttractions(
    city.latitude,
    city.longitude
  );

  // Weather
  const weather = await getWeather(
    city.latitude,
    city.longitude
  );

  // Hotels
  const hotels = (await getHotelsByCity(city.city))
    .sort((a, b) => b.rating - a.rating)
    .slice(0, 5);

  // Restaurants
  const restaurants = (await getRestaurantsByCity(city.city))
    .slice(0, 10);

  // Smart Budget Calculation
  const budgetPlan = calculateBudget(
    budget,
    days,
    hotels,
    restaurants
  );

  // Build AI Prompt
  const prompt = buildTripPrompt({
    destination: city,
    weather,
    hotels,
    restaurants,
    attractions,
    budgetPlan,
    preferences: {
      budget,
      days,
      travelType,
      interests,
    },
  });

  // Generate AI itinerary
  const aiItinerary = await generateItinerary(prompt);

  return {
    destination: city,
    hotels,
    restaurants,
    attractions,
    weather,
    budgetPlan,
    aiItinerary,

    preferences: {
      budget,
      days,
      travelType,
      interests,
    },

    summary: {
      hotelCount: hotels.length,
      restaurantCount: restaurants.length,
      attractionCount: attractions.length,
    }
    };
}