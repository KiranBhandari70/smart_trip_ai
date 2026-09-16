import mongoose from "mongoose";
import dotenv from "dotenv";
import City from "../models/DataSetModels/cityModel.js";
import Restaurant from "../models/DataSetModels/restaurantsModel.js";

dotenv.config({ path: "./.env" });

const migrate = async () => {
  try {
    await mongoose.connect(process.env.MONGODB_URI);
    console.log("Connected to MongoDB for migration...");

    // Update Cities
    const cities = await City.find({ location: { $exists: false } });
    console.log(`Migrating ${cities.length} cities...`);
    for (const city of cities) {
      if (city.latitude && city.longitude) {
        city.location = {
          type: "Point",
          coordinates: [city.longitude, city.latitude],
        };
        await city.save();
      }
    }

    console.log("Migration completed successfully!");
    process.exit(0);
  } catch (error) {
    console.error("Migration failed:", error);
    process.exit(1);
  }
};

migrate();
