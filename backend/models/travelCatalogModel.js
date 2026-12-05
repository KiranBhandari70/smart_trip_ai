// Mongoose data model for storing curated Nepal travel catalog records in MongoDB.
// Holds synced destination, hotel, restaurant, activity, and transport entries from the dataset files.

import mongoose from "mongoose";

// Schema representing one catalog record identified by its category (`catalogType`) and unique `sourceId`.
const travelCatalogSchema = new mongoose.Schema({
  // Category name (e.g., attractions, accommodations, restaurants), source record ID, and original sort order.
  catalogType: { type: String, required: true },
  sourceId: { type: String, required: true },
  sourceOrder: { type: Number, required: true },
  // Raw JSON payload of the travel item plus sync version metadata for safe upserts and cleanup.
  data: { type: mongoose.Schema.Types.Mixed, required: true },
  syncVersion: { type: String, required: true },
  sourceUpdatedAt: { type: Date, default: Date.now },
}, { timestamps: true, minimize: false });

// Database indexes ensuring fast lookups and preventing duplicate records for the same catalogType and sourceId.
travelCatalogSchema.index({ catalogType: 1, sourceId: 1 }, { unique: true });
travelCatalogSchema.index({ catalogType: 1, syncVersion: 1 });

// Reuse existing compiled model if already loaded, otherwise create and export TravelCatalog.
const TravelCatalog = mongoose.models.TravelCatalog || mongoose.model("TravelCatalog", travelCatalogSchema);
export default TravelCatalog;
