import mongoose from "mongoose";

const tripSchema = new mongoose.Schema(
  {
    user: {
      type: mongoose.Schema.Types.ObjectId,
      ref: "User",
      required: true,
    },

    destination: {
      type: String,
      required: true,
    },

    budget: Number,

    duration: Number,

    travelType: String,

    interests: [String],

    // Store the complete AI response
    itinerary: {
      type: mongoose.Schema.Types.Mixed,
      required: true,
    },

    isSaved: {
      type: Boolean,
      default: true,
    },
  },
  {
    timestamps: true,
  }
);

export default mongoose.model("Trip", tripSchema);