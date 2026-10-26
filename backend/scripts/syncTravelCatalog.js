import mongoose from "mongoose";
import { config } from "../config/env.js";
import { syncTravelCatalog } from "../services/travelCatalogService.js";

if (!config.mongodbUri) {
  throw new Error("MONGODB_URI is not configured.");
}

try {
  await mongoose.connect(config.mongodbUri);
  const result = await syncTravelCatalog();
  console.info(JSON.stringify(result, null, 2));
} finally {
  await mongoose.disconnect();
}
