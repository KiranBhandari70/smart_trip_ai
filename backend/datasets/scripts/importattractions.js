import fs from "fs";
import path from "path";
import csv from "csv-parser";
import dotenv from "dotenv";
import { fileURLToPath } from "url";
import connectDB from "../../config/db.js";
import Attraction from "../../models/touristattractionmodel.js";

dotenv.config();

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const destinations = [];

const csvFile = path.join(
  __dirname,
  "../raw/Tourist_Destinations.csv"
);

const importDestinations = async () => {
  try {
    // Connect to MongoDB
    await connectDB();

    fs.createReadStream(csvFile)
      .pipe(csv())
      .on("data", (row) => {
        destinations.push({
          destinationName:
            row["Destination Name"]?.trim(),

          country:
            row["Country"]?.trim(),

          continent:
            row["Continent"]?.trim(),

          type:
            row["Type"]?.trim(),

          avgCostPerDay:
            Number(
              row["Avg Cost (USD/day)"]
            ),

          bestSeason:
            row["Best Season"]?.trim(),

          avgRating:
            Number(
              row["Avg Rating"]
            ),

          annualVisitors:
            Number(
              row["Annual Visitors (M)"]
            ),

          unescoSite:
            row["UNESCO Site"]
              ?.trim()
              .toLowerCase() === "yes",
        });
      })

      .on("end", async () => {
        try {
          console.log(
            `📦 Read ${destinations.length} destinations`
          );

          // Optional:
          // Delete existing destinations
          await Attraction.deleteMany();

          // Insert new destinations
          await Attraction.insertMany(
            destinations
          );

          console.log(
            "✅ Destinations imported successfully!"
          );

          process.exit(0);
        } catch (error) {
          console.error(
            "❌ Error importing destinations:",
            error
          );

          process.exit(1);
        }
      })

      .on("error", (error) => {
        console.error(
          "❌ Error reading CSV:",
          error
        );

        process.exit(1);
      });
  } catch (error) {
    console.error(
      "❌ Database connection error:",
      error
    );

    process.exit(1);
  }
};

importDestinations();