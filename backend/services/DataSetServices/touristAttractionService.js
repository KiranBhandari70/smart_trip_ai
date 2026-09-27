import Attraction from "../../models/DataSetModels/touristAttractionModel.js";

/**
 * Search attractions by destination name
 */
export const searchAttractions = async (query) => {
  if (!query) {
    throw new Error("Search query is required.");
  }

  return await Attraction.find({
    destinationName: { $regex: query, $options: "i" },
  })
    .select(
      "destinationName country continent type avgCostPerDay bestSeason avgRating annualVisitors unescoSite"
    )
    .limit(10);
};

/**
 * Get attraction by ID
 */
export const getAttractionById = async (id) => {
  return await Attraction.findById(id);
};

/**
 * Get all attractions
 */
export const getAllAttractions = async () => {
  return await Attraction.find().limit(100);
};

/**
 * Get attractions by country
 */
export const getAttractionsByCountry = async (country) => {
  return await Attraction.find({
    country: { $regex: country, $options: "i" },
  });
};

/**
 * Get attractions by type
 */
export const getAttractionsByType = async (type) => {
  return await Attraction.find({
    type: { $regex: type, $options: "i" },
  });
};