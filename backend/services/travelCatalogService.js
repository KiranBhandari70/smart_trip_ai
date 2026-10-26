import { randomUUID } from "node:crypto";
import TravelCatalog from "../models/travelCatalogModel.js";
import { getTravelCatalog as fetchTravelCatalog } from "./pythonAiClient.js";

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
const WRITE_BATCH_SIZE = 500;

const sourceKey = (value, index) => {
  if (value === undefined || value === null || String(value).trim() === "") {
    throw new Error(`Travel catalog row ${index + 1} is missing its source ID.`);
  }
  return String(value).trim();
};

/** Fetch and idempotently replace the persisted snapshot of the Python catalog. */
export const syncTravelCatalog = async ({
  catalogModel = TravelCatalog,
  catalogFetcher = fetchTravelCatalog,
  syncVersion = randomUUID(),
} = {}) => {
  const catalog = await catalogFetcher();
  const categories = Object.entries(CATALOG_ID_FIELDS);
  for (const [catalogType, idField] of categories) {
    if (!Array.isArray(catalog[catalogType])) {
      throw new Error(`Python travel catalog is missing the '${catalogType}' collection.`);
    }
  }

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

  // Prune only after every category has been written, so a failed download or
  // write never deletes the last known good catalog snapshot.
  await catalogModel.deleteMany({ syncVersion: { $ne: syncVersion } });
  for (const [catalogType, expectedCount] of Object.entries(counts)) {
    const storedCount = await catalogModel.countDocuments({ catalogType });
    if (storedCount !== expectedCount) {
      throw new Error(`MongoDB catalog verification failed for '${catalogType}': expected ${expectedCount}, found ${storedCount}.`);
    }
  }
  return { syncVersion, counts, total: Object.values(counts).reduce((sum, count) => sum + count, 0) };
};

/** Return the Mongo snapshot in the same shape as the Python catalog endpoint. */
export const readTravelCatalog = async ({ catalogModel = TravelCatalog } = {}) => {
  const rows = await catalogModel.find({}).sort({ catalogType: 1, sourceOrder: 1 }).lean();
  if (!rows.length) return null;
  const catalog = Object.fromEntries(Object.keys(CATALOG_ID_FIELDS).map((key) => [key, []]));
  for (const row of rows) {
    if (catalog[row.catalogType]) catalog[row.catalogType].push(row.data);
  }
  return catalog;
};

/** Prefer persisted data; populate an empty database from the live AI catalog. */
export const getStoredOrFreshTravelCatalog = async () => {
  const stored = await readTravelCatalog();
  if (stored) return stored;
  await syncTravelCatalog();
  return (await readTravelCatalog()) ?? null;
};
