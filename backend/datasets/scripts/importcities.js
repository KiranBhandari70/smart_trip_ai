import fs from "fs";
import path from "path";
import csv from "csv-parser";
import dotenv from "dotenv";
import { fileURLToPath } from "url";

import connectDB from "../../config/db.js";
import City from "../../models/cityModel.js";

dotenv.config();

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const cities = [];

const csvFile = path.join(__dirname, "../raw/worldcities.csv");

const importCities = async () => {
  try {
    // Connect to MongoDB
    await connectDB();

    fs.createReadStream(csvFile)
      .pipe(csv())
      .on("data", (row) => {
        cities.push({
          city: row.city,
          city_ascii: row.city_ascii,
          country: row.country,
          iso2: row.iso2,
          iso3: row.iso3,
          admin_name: row.admin_name,
          capital: row.capital,
          population: Number(row.population),
          latitude: Number(row.lat),
          longitude: Number(row.lng),
          cityId: row.id,
        });
      })
      .on("end", async () => {
        try {
          console.log(`Read ${cities.length} cities`);

          await City.deleteMany(); // optional, clears old data

          await City.insertMany(cities);

          console.log("Cities imported successfully!");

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

importCities();