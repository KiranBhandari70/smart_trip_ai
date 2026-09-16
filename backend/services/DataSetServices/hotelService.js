import Hotel from "../../models/DataSetModels/hotelModel.js";

/**
 * Get all hotels
 */
export const getAllHotels = async () => {
  return await Hotel.find().limit(100);
};

/**
 * Search hotels by city
 */
export const searchHotels = async (city) => {
  if (!city) {
    throw new Error("City is required.");
  }

  return await Hotel.find({
    city: { $regex: city, $options: "i" },
  })
    .select(
      "hotel_id name city neighborhood distance_km price_per_night rating review_count amenities available_rooms"
    )
    .limit(20);
};

/**
 * Get hotel by ID
 */
export const getHotelById = async (id) => {
  return await Hotel.findById(id);
};

/**
 * Filter hotels
 */
export const filterHotels = async ({
  city,
  maxPrice,
  minRating,
}) => {
  const query = {};

  if (city) {
    query.city = { $regex: city, $options: "i" };
  }

  if (maxPrice) {
    query.price_per_night = { $lte: Number(maxPrice) };
  }

  if (minRating) {
    query.rating = { $gte: Number(minRating) };
  }

  return await Hotel.find(query).limit(20);
};

export const getHotelsByCity = async (city) => {
    return await Hotel.find({
        city: { $regex: city, $options: "i" }
    });
};

/**
 * Fallback: Search hotels by city name or neighboring areas
 */
export const searchHotelsFallback = async (city) => {
  return await Hotel.find({
    $or: [
      { city: { $regex: city, $options: "i" } },
      { neighborhood: { $regex: city, $options: "i" } }
    ]
  }).limit(20);
};
