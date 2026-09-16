/**
 * Smart Budget Planner
 */

export const calculateBudget = (
  totalBudget,
  days,
  hotels,
  restaurants
) => {

  // Average hotel price
  const avgHotelPrice =
    hotels.length > 0
      ? hotels.reduce(
          (sum, hotel) => sum + hotel.price_per_night,
          0
        ) / hotels.length
      : 0;

  // Average restaurant cost
  const avgMealPrice =
    restaurants.length > 0
      ? restaurants.reduce(
          (sum, restaurant) =>
            sum + restaurant.averageCostForTwo / 2,
          0
        ) / restaurants.length
      : 0;

  // Estimated Costs
  const hotelCost = Math.round(avgHotelPrice * days);

  const foodCost = Math.round(avgMealPrice * 3 * days);

  const transportCost = Math.round(totalBudget * 0.10);

  const activityCost = Math.round(totalBudget * 0.15);

  const estimatedTotal =
    hotelCost +
    foodCost +
    transportCost +
    activityCost;

  return {
    totalBudget,

    estimatedTotal,

    remainingBudget:
      totalBudget - estimatedTotal,

    hotel: {
      averagePerNight: Math.round(avgHotelPrice),
      estimated: hotelCost,
    },

    food: {
      averageMeal: Math.round(avgMealPrice),
      estimated: foodCost,
    },

    transport: transportCost,

    activities: activityCost,

    dailyBudget: Math.round(totalBudget / days),
  };
};