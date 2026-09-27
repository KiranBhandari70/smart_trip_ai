import City from "../../models/DataSetModels/cityModel.js";

/**
 * Search cities by name
 */
export const searchCities = async (query) => {
  if (!query) {
    throw new Error("Search query is required.");
  }

  return await City.find({
    city: { $regex: query, $options: "i" },
  })
.select(
  "city city_ascii country admin_name latitude longitude population iso2 iso3"
)    .limit(10);
};

/**
 * Get city details
 */
export const getCityById = async (id) => {
  return await City.findById(id);
};

/**
 * Get all cities (optional)
 */
export const getAllCities = async () => {
  return await City.find().limit(100);
};

export const getCityByName = async (city) => {
    return await City.findOne({
        city: { $regex: `^${city}$`, $options: "i" }
    });
};

/**
 * Find the nearest city in the database to given coordinates
 */
export const findNearestCity = async (latitude, longitude) => {
  return await City.findOne({
    location: {
      $near: {
        $geometry: {
          type: "Point",
          coordinates: [longitude, latitude],
        },
      },
    },
  });
};
