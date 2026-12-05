// Standalone command-line maintenance script for syncing the Nepal travel catalog into MongoDB.
// Developers can run this script directly to import or refresh curated travel datasets and print a JSON summary.

import mongoose from "mongoose";
import { config } from "../config/env.js";
import { syncTravelCatalog } from "../services/travelCatalogService.js";

// Stop immediately with a clear error if MONGODB_URI is missing from the .env configuration.
if (!config.mongodbUri) {
  throw new Error("MONGODB_URI is not configured.");
}

// Connect to MongoDB, execute the full travel catalog sync, print the record counts, and cleanly close the connection.
try {
  await mongoose.connect(config.mongodbUri);
  const result = await syncTravelCatalog();
  console.info(JSON.stringify(result, null, 2));
} finally {
  // Always disconnect from MongoDB so the CLI script exits cleanly even if an error occurs.
  await mongoose.disconnect();
}
