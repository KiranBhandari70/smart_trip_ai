import Restaurant from "../../models/DataSetModels/restaurantsModel.js";

/**
 * Get all restaurants
 */
export const getAllRestaurants = async () => {
  return await Restaurant.find().limit(100);
};

/**
 * Search restaurants by city
 */
export const searchRestaurants = async (city) => {
  if (!city) {
    throw new Error("City is required.");
  }

  return await Restaurant.find({
    city: { $regex: city, $options: "i" },
  })
    .select(
      "restaurantId restaurantName city cuisines averageCostForTwo aggregateRating votes locality address"
    )
    .limit(20);
};

/**
 * Get restaurant by ID
 */
export const getRestaurantById = async (id) => {
  return await Restaurant.findById(id);
};

/**
 * Filter restaurants
 */
export const filterRestaurants = async ({
  city,
  cuisine,
  maxCost,
  minRating,
}) => {
  const query = {};

  if (city) {
    query.city = { $regex: city, $options: "i" };
  }

  if (cuisine) {
    query.cuisines = {
      $regex: cuisine,
      $options: "i",
    };
  }

  if (maxCost) {
    query.averageCostForTwo = {
      $lte: Number(maxCost),
    };
  }

  if (minRating) {
    query.aggregateRating = {
      $gte: Number(minRating),
    };
  }

  return await Restaurant.find(query).limit(20);
};

export const getRestaurantsByCity = async (city) => {
    return await Restaurant.find({
        city: { $regex: city, $options: "i" }
    });
};