import mongoose from "mongoose";

const citySchema = new mongoose.Schema(
    {
      city: {
        type: String,
        required: true,
      },
      country: {
        type: String,
        required: true,
      },
      latitude: Number,
      longitude: Number,
    },
    {
      timestamps: true,
    }
);

export default mongoose.model("City", citySchema);