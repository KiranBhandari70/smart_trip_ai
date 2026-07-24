import { getCityByName } from "./cityservice.js";
import { getHotelsByCity } from "./hotelservice.js";
import { getRestaurantsByCity } from "./restaurantservice.js";
import { getNearbyAttractions } from "./osmservice.js";
import { getWeather } from "./weatherservice.js";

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

  // Find nearby attractions from OpenStreetMap
  const attractions = await getNearbyAttractions(
    city.latitude,
    city.longitude
  );

  const weather = await getWeather(
    city.latitude,
    city.longitude
  );


  // Find hotels
const hotels = (await getHotelsByCity(city.city))
  .filter(h => h.price_per_night <= budget / days)
  .sort((a, b) => b.rating - a.rating)
  .slice(0, 5);
  // Find restaurants
  const restaurants = await getRestaurantsByCity(city.city);

return {
  destination: city,
  hotels,
  restaurants,
  attractions,
  weather,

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
  },
};
};