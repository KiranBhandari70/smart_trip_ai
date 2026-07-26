import mongoose from "mongoose";

const attractionSchema = new mongoose.Schema(
  {
    destinationName: {
      type: String,
      required: true,
      trim: true,
    },

    country: {
      type: String,
      required: true,
      trim: true,
    },

    continent: {
      type: String,
      required: true,
      trim: true,
    },

    type: {
      type: String,
      required: true,
      trim: true,
    },

    avgCostPerDay: {
      type: Number,
      required: true,
    },

    bestSeason: {
      type: String,
      required: true,
      trim: true,
    },

    avgRating: {
      type: Number,
      required: true,
    },

    annualVisitors: {
      type: Number,
      required: true,
    },

    unescoSite: {
      type: Boolean,
      default: false,
    },
  },
  {
    timestamps: true,
  }
);

export default mongoose.model("Attraction", attractionSchema);