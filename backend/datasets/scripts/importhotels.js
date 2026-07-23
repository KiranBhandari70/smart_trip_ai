import fs from "fs";
import path from "path";
import csv from "csv-parser";
import dotenv from "dotenv";
import { fileURLToPath } from "url";

import connectDB from "../../config/db.js";
import Hotel from "../../models/hotelmodels.js";

dotenv.config();

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const hotels = [];

const csvFile = path.join(__dirname, "../raw/hotels.csv");

const importHotels = async () => {
  try {
    // Connect to MongoDB
    await connectDB();

    fs.createReadStream(csvFile)
      .pipe(csv())
      .on("data", (row) => {
        hotels.push({
          hotel_id: row.hotel_id,
          name: row.name,
          city: row.city,
          neighborhood: row.neighborhood,
          distance_km: row.distance_km,
          price_per_night: row.price_per_night,
          rating: row.rating,
          review_count: row.review_count,
          amenities: row.amenities,
          available_rooms: row.available_rooms,

        });
      })
      .on("end", async () => {
        try {
          console.log(`Read ${hotels.length} hotels`);

          await Hotel.deleteMany(); // optional, clears old data

          await Hotel.insertMany(hotels);

          console.log("Hotels imported successfully!");

          process.exit();
        } catch (err) {
          console.error(err);
          process.exit(1);
        }
      });
  } catch (error) {
    console.error(error);
    process.exit(1);
  }
};

importHotels();