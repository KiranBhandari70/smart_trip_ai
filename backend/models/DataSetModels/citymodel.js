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
    location: {
      type: { type: String, default: "Point" },
      coordinates: [Number], // [longitude, latitude]
    },
    cityId: String,
  },
  {
    timestamps: true,
  }
);

citySchema.index({ location: "2dsphere" });
citySchema.index({ city: "text" });

// Pre-save hook to set location field
citySchema.pre("save", function (next) {
  if (this.latitude && this.longitude) {
    this.location = {
      type: "Point",
      coordinates: [this.longitude, this.latitude],
    };
  }
  next();
});

export default mongoose.model("City", citySchema);

