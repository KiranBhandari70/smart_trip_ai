import { getCityByName } from "./cityservice.js";
import { getHotelsByCity } from "./hotelservice.js";
import { getRestaurantsByCity } from "./restaurantservice.js";

/**
 * Generate trip data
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

  // Find hotels
  const hotels = await getHotelsByCity(city.city);

  // Find restaurants
  const restaurants = await getRestaurantsByCity(city.city);

  return {
    destination: city,
    hotels,
    restaurants,

    preferences: {
      budget,
      days,
      travelType,
      interests,
    },

    summary: {
      hotelCount: hotels.length,
      restaurantCount: restaurants.length,
    },
  };
};