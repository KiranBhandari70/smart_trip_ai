export const buildTripPrompt = ({
  destination,
  weather,
  hotels,
  restaurants,
  attractions,
  budgetPlan,
  preferences,
}) => {
  return `
You are an expert travel planner.

Generate a detailed ${preferences.days}-day travel itinerary.

Destination:
${destination.city}, ${destination.country}

Travel Type:
${preferences.travelType}

Interests:
${preferences.interests.join(", ")}

Budget:
Total: ${budgetPlan.totalBudget}
Hotel Budget: ${budgetPlan.hotel}
Food Budget: ${budgetPlan.food}
Transport Budget: ${budgetPlan.transport}
Activities Budget: ${budgetPlan.activities}

Current Weather:
${weather.weather}
Temperature: ${weather.temperature}°C

Recommended Hotels:
${hotels
  .map(
    (hotel) =>
      `- ${hotel.name} (Rating: ${hotel.rating}, Price: ${hotel.price_per_night})`
  )
  .join("\n")}

Recommended Restaurants:
${restaurants
  .slice(0, 10)
  .map(
    (restaurant) =>
      `- ${restaurant.restaurantName} (${restaurant.cuisines.join(", ")})`
  )
  .join("\n")}

Nearby Attractions:
${attractions
  .slice(0, 15)
  .map(
    (place) =>
      `- ${place.tags?.name || "Unknown Place"} (${place.tags?.tourism || "Attraction"})`
  )
  .join("\n")}

Generate:

1. Day-wise itinerary.
2. Suggested hotel.
3. Suggested restaurants for each day.
4. Suggested attractions.
5. Budget tips.
6. Transportation suggestions.
7. Final travel tips.

Return the answer in clean Markdown.
`;
};