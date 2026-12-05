// This service synchronizes and caches Smart Trip AI's trained Nepal travel dataset inside MongoDB.
// It fetches all 10 catalog collections (districts, destinations, attractions, hotels, routes, food, etc.)
// from the Python AI service, bulk-upserts them in batches, and serves fast cached reads for chat and UI endpoints.

import { randomUUID } from "node:crypto";
import TravelCatalog from "../models/travelCatalogModel.js";
import { getTravelCatalog as fetchTravelCatalog } from "./pythonAiClient.js";

// Maps each catalog collection name to the unique primary-key field used inside its Python dataset rows.
const CATALOG_ID_FIELDS = {
  districts: "district_id",
  destinations: "destination_id",
  attractions: "attraction_id",
  activities: "activity_id",
  food: "food_id",
  experiences: "experience_id",
  seasonality: "seasonality_id",
  transportation: "dotm_route_id",
  accommodations: "hotel_id",
  rooms: "room_id",
};
// Maximum number of MongoDB upsert operations sent per bulkWrite batch to keep memory usage low.
const WRITE_BATCH_SIZE = 500;

// Validates and trims a catalog row's unique source ID, throwing an error if a dataset record is missing its ID.
const sourceKey = (value, index) => {
  if (value === undefined || value === null || String(value).trim() === "") {
    throw new Error(`Travel catalog row ${index + 1} is missing its source ID.`);
  }
  return String(value).trim();
};

// Fetches the latest catalog from the Python AI service, bulk-upserts every category into MongoDB, removes stale rows, and verifies counts.
export const syncTravelCatalog = async ({
  catalogModel = TravelCatalog,
  catalogFetcher = fetchTravelCatalog,
  syncVersion = randomUUID(),
} = {}) => {
  const catalog = await catalogFetcher();
  const categories = Object.entries(CATALOG_ID_FIELDS);
  // Confirm every expected collection array is present before modifying the database.
  for (const [catalogType, idField] of categories) {
    if (!Array.isArray(catalog[catalogType])) {
      throw new Error(`Python travel catalog is missing the '${catalogType}' collection.`);
    }
  }

  // Upsert rows for each catalog category in batches of 500, stamping them with the current syncVersion UUID.
  const counts = {};
  for (const [catalogType, idField] of categories) {
    const rows = catalog[catalogType];
    const operations = rows.map((data, index) => ({
      updateOne: {
        filter: { catalogType, sourceId: sourceKey(data?.[idField], index) },
        update: { $set: { data, sourceOrder: index, syncVersion, sourceUpdatedAt: new Date() } },
        upsert: true,
      },
    }));
    for (let offset = 0; offset < operations.length; offset += WRITE_BATCH_SIZE) {
      await catalogModel.bulkWrite(operations.slice(offset, offset + WRITE_BATCH_SIZE), { ordered: false });
    }
    counts[catalogType] = rows.length;
  }

  // Delete outdated documents from previous sync versions and verify stored counts match the source dataset.
  await catalogModel.deleteMany({ syncVersion: { $ne: syncVersion } });
  for (const [catalogType, expectedCount] of Object.entries(counts)) {
    const storedCount = await catalogModel.countDocuments({ catalogType });
    if (storedCount !== expectedCount) {
      throw new Error(`MongoDB catalog verification failed for '${catalogType}': expected ${expectedCount}, found ${storedCount}.`);
    }
  }
  return { syncVersion, counts, total: Object.values(counts).reduce((sum, count) => sum + count, 0) };
};

// Reads all cached catalog rows from MongoDB in their original dataset order and groups them by collection name.
export const readTravelCatalog = async ({ catalogModel = TravelCatalog } = {}) => {
  const rows = await catalogModel.find({}).sort({ catalogType: 1, sourceOrder: 1 }).lean();
  if (!rows.length) return null;
  const catalog = Object.fromEntries(Object.keys(CATALOG_ID_FIELDS).map((key) => [key, []]));
  for (const row of rows) {
    if (catalog[row.catalogType]) catalog[row.catalogType].push(row.data);
  }
  return catalog;
};

// Returns the MongoDB-cached travel catalog immediately if populated, or triggers a fresh sync from Python first.
export const getStoredOrFreshTravelCatalog = async () => {
  const stored = await readTravelCatalog();
  if (stored) return stored;
  await syncTravelCatalog();
  return (await readTravelCatalog()) ?? null;
};
