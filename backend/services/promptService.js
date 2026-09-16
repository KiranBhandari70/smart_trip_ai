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
You are Smart Trip AI, an expert travel planner.

Create a personalized travel itinerary based ONLY on the information provided below.

=========================
TRIP INFORMATION
=========================

Destination:
${destination.city}, ${destination.country}

Duration:
${preferences.days} days

Travel Type:
${preferences.travelType}

Interests:
${preferences.interests.join(", ")}

=========================
WEATHER
=========================

Weather: ${weather?.weather ?? "Unknown"}
Description: ${weather?.description ?? ""}
Temperature: ${weather?.temperature ?? "Unknown"}°C

=========================
BUDGET
=========================

Total Budget: ${budgetPlan.totalBudget}

Estimated Hotel Cost:
${budgetPlan.hotel.estimated}

Estimated Food Cost:
${budgetPlan.food.estimated}

Estimated Transport Cost:
${budgetPlan.transport}

Estimated Activities Cost:
${budgetPlan.activities}

Remaining Budget:
${budgetPlan.remainingBudget}

=========================
AVAILABLE HOTELS
=========================

${hotels
  .map(
    (hotel) => `
Name: ${hotel.name}
Price: ${hotel.price_per_night}
Rating: ${hotel.rating}
Amenities: ${(hotel.amenities || []).join(", ")}
`
  )
  .join("\n")}

=========================
AVAILABLE RESTAURANTS
=========================

${restaurants
  .map(
    (restaurant) => `
Name: ${restaurant.restaurantName}
Cuisine: ${(restaurant.cuisines || []).join(", ")}
Rating: ${restaurant.aggregateRating}
Average Cost: ${restaurant.averageCostForTwo}
`
  )
  .join("\n")}

=========================
AVAILABLE ATTRACTIONS
=========================

${attractions
  .slice(0, 20)
  .map(
    (place) => `
Name: ${place.tags?.name || "Unknown"}
Type: ${
      place.tags?.tourism ||
      place.tags?.historic ||
      place.tags?.natural ||
      "Attraction"
    }
`
  )
  .join("\n")}

=========================
IMPORTANT
=========================

Use ONLY the hotels listed above.

Use ONLY the restaurants listed above.

Prefer the listed attractions.

Respect the traveler's budget.

Distribute activities across ${preferences.days} days.

Return ONLY valid JSON.

Do not include markdown.

Do not include explanations.

Output exactly in this format:

{
  "title": "Short catchy title",
  "summary": "High-level summary of the trip",
  "estimatedBudget": 0,
  "days": [
    {
      "day": 1,
      "activities": [
        {
          "startTime": "09:00 AM",
          "title": "Activity Name",
          "description": "Short engaging description including location if applicable",
          "estimatedCost": 0
        }
      ]
    }
  ],
  "travelTips": ["Tip 1", "Tip 2"]
}
`;
};
