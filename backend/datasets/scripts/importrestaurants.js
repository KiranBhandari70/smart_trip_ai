import fs from "fs";
import path from "path";
import csv from "csv-parser";
import dotenv from "dotenv";
import { fileURLToPath } from "url";

import connectDB from "../../config/db.js";
import Restaurant from "../../models/restaurantsmodel.js";

dotenv.config();

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const restaurants = [];

const csvFile = path.join(__dirname, "../raw/restaurants.csv");

const importRestaurants = async () => {
  try {
    // Connect to MongoDB
    await connectDB();

    fs.createReadStream(csvFile)
      .pipe(csv())
      .on("data", (row) => {
         restaurants.push({
           restaurantId: Number(row["Restaurant ID"]),
           restaurantName: row["Restaurant Name"],
           countryCode: Number(row["Country Code"]),
           city: row["City"],
           address: row["Address"],
           locality: row["Locality"],
           localityVerbose: row["Locality Verbose"],
           longitude: Number(row["Longitude"]),
           latitude: Number(row["Latitude"]),

           cuisines: row["Cuisines"]
             ? row["Cuisines"].split(",").map((item) => item.trim())
             : [],

           averageCostForTwo: Number(row["Average Cost for two"]),
           currency: row["Currency"],

           hasTableBooking:
             row["Has Table booking"]?.trim().toLowerCase() === "yes",

           hasOnlineDelivery:
             row["Has Online delivery"]?.trim().toLowerCase() === "yes",

           isDeliveringNow:
             row["Is delivering now"]?.trim().toLowerCase() === "yes",

           switchToOrderMenu:
             row["Switch to order menu"]?.trim().toLowerCase() === "yes",

           priceRange: Number(row["Price range"]),
           aggregateRating: Number(row["Aggregate rating"]),
           ratingColor: row["Rating color"],
           ratingText: row["Rating text"],
           votes: Number(row["Votes"]),
         });
       })
      .on("end", async () => {
        try {
          console.log(`Read ${restaurants.length} restaurants`);

          await Restaurant.deleteMany(); // optional, clears old data

          await Restaurant.insertMany(restaurants);

          console.log("Restaurant imported successfully!");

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

importRestaurants();