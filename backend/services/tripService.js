import { getCityByName, findNearestCity } from "../services/DataSetServices/cityService.js";
import { getHotelsByCity } from "../services/DataSetServices/hotelService.js";
import { getRestaurantsByCity, findNearestRestaurants } from "../services/DataSetServices/restaurantService.js";
import { getNearbyAttractions } from "./APIServices/osmService.js";
import { getWeather } from "./APIServices/weatherService.js";
import { buildTripPrompt } from "./promptService.js";
import { generateItinerary } from "./APIServices/aiService.js";
import { calculateBudget } from "./budgetService.js";
import { getCoordinates } from "./APIServices/geocodingService.js";
import axios from "axios";

const retrieveRagContext = async ({
  destination,
  country,
  travelType,
  interests,
  days,
  budget,
  attractions,
}) => {
  try {
    const response = await axios.post(
      "http://127.0.0.1:8000/retrieve-context",
      {
        destination,
        country,
        travelType,
        interests,
        days,
        budget,
        attractions,
      }
    );

    return response.data.context;
  } catch (error) {
    console.error(
      "❌ RAG Context Retrieval Failed:",
      error.response?.data || error.message
    );

    return {
      attractions: [],
    };
  }
};

/**
 * Generate Smart AI Trip with intelligent fallbacks
 */
export const generateTrip = async (tripData) => {
  const {
    destination,
    budget,
    days,
    travelType,
    interests,
  } = tripData;

  // 1. Try to find the city in our local DB
  let city = await getCityByName(destination);
  let resolvedLat, resolvedLon;
  let useFallbackData = false;

  if (!city) {
    // Destination not in DB - Try external Geocoding
    const externalCoords = await getCoordinates(destination);

    if (externalCoords) {
      resolvedLat = externalCoords.latitude;
      resolvedLon = externalCoords.longitude;

      // Find the city in our DB that is closest to these coordinates
      city = await findNearestCity(resolvedLat, resolvedLon);

      if (city) {
        console.log(`📍 Destination "${destination}" not in DB. Using nearest city: ${city.city}`);
        useFallbackData = true;
      }
    }
  } else {
    resolvedLat = city.latitude;
    resolvedLon = city.longitude;
  }

  // If still no city or coordinates, we use a generic placeholder to avoid blank replies
  if (!city) {
    city = {
        city: destination,
        country: "the requested region",
        latitude: resolvedLat || 0,
        longitude: resolvedLon || 0
    };
  }

  // 2. Fetch Contextual Data (Hotels, Restaurants, Attractions, Weather)

  // Nearby attractions from OSM (Always based on actual coordinates)
  const attractions = await getNearbyAttractions(
    resolvedLat || city.latitude,
    resolvedLon || city.longitude
  );

  // Weather (Based on actual coordinates)
  const weather = await getWeather(
    resolvedLat || city.latitude,
    resolvedLon || city.longitude
  );

  // 3. Send user preferences + live data to Python RAG service
  const ragResponse = await axios.post(
    "http://127.0.0.1:8000/retrieve-context",
    {
      query: `${destination} trip with interests in ${interests.join(", ")}`,
      preferences: {
        destination,
        country: city.country,
        travelType,
        interests,
        days,
        budget,
        lat: resolvedLat || city.latitude,
        lon: resolvedLon || city.longitude
      }
    }
  );


  const ragContext = ragResponse.data.context;

  console.log("🧠 RAG Context:", ragContext);

  // Hotels (Fallback to nearest city if needed)
  let hotels = await getHotelsByCity(city.city);
  if (hotels.length === 0) {
      // Try to find generic highly rated hotels if no exact match
      hotels = await getHotelsByCity("Kathmandu"); // Generic default for Nepal apps or just empty
  }
  hotels = hotels.sort((a, b) => b.rating - a.rating).slice(0, 5);

  // Restaurants (Try by coordinates first, then city name)
  let restaurants = [];
  if (resolvedLat && resolvedLon) {
      restaurants = await findNearestRestaurants(resolvedLat, resolvedLon);
  }

  if (restaurants.length === 0) {
      restaurants = await getRestaurantsByCity(city.city);
  }
  restaurants = restaurants.slice(0, 10);

  // 3. Smart Budget Calculation
  const budgetPlan = calculateBudget(
    budget,
    days,
    hotels,
    restaurants
  );

  // 4. Generate AI itinerary using the Python Agent
  return await generateItinerary({
    preferences: {
      destination,
      budget,
      days,
      travelType,
      interests,
      lat: resolvedLat || city.latitude,
      lon: resolvedLon || city.longitude
    },
    context: {
      weather,
      attractions: ragContext.recommended_places || [],
      hotels,
      restaurants
    }
  });


};


