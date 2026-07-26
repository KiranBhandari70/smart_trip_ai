import mongoose from "mongoose";

const restaurantSchema = new mongoose.Schema(
  {
    restaurantId: {
      type: Number,
    },

    restaurantName: {
      type: String,
      trim: true,
    },

    countryCode: {
      type: Number,
    },

    city: {
      type: String,
      trim: true,
    },

    address: {
      type: String,
      trim: true,
    },

    locality: {
      type: String,
      trim: true,
    },

    localityVerbose: {
      type: String,
      trim: true,
    },

    longitude: {
      type: Number,
    },

    latitude: {
      type: Number,
    },

    cuisines: {
      type: [String],
      default: [],
    },

    averageCostForTwo: {
      type: Number,
    },

    currency: {
      type: String,
    },

    hasTableBooking: {
      type: Boolean,
      default: false,
    },

    hasOnlineDelivery: {
      type: Boolean,
      default: false,
    },

    isDeliveringNow: {
      type: Boolean,
      default: false,
    },

    switchToOrderMenu: {
      type: Boolean,
      default: false,
    },

    priceRange: {
      type: Number,
      min: 1,
      max: 4,
    },

    aggregateRating: {
      type: Number,
      min: 0,
      max: 5,
    },

    ratingColor: {
      type: String,
    },

    ratingText: {
      type: String,
    },

    votes: {
      type: Number,
      default: 0,
    },
  },
  {
    timestamps: true,
  }
);

restaurantSchema.index({ latitude: 1, longitude: 1 });
restaurantSchema.index({ restaurantName: "text" });

const Restaurant = mongoose.model("Restaurant", restaurantSchema);


export default Restaurant;