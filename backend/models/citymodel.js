import mongoose from "mongoose";

const citySchema = new mongoose.Schema(
  {
    city: {
      type: String,
      required: true,
    },
    city_ascii: String,
    country: String,
    iso2: String,
    iso3: String,
    admin_name: String,
    capital: String,
    population: Number,
    latitude: Number,
    longitude: Number,
    cityId: String,
  },
  {
    timestamps: true,
  }
);

export default mongoose.model("City", citySchema);