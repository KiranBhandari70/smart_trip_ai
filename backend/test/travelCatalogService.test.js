// Backend unit tests for the MongoDB travel catalog synchronization and reading service.
// Verifies that all 10 AI dataset collections sync atomically before old records are pruned,
// incomplete snapshots are rejected safely, and stored documents reconstruct back into grouped arrays.
import test from "node:test";
import assert from "node:assert/strict";
import { readTravelCatalog, syncTravelCatalog } from "../services/travelCatalogService.js";

// Helper returning a complete mock catalog snapshot with one sample record in each of the 10 categories.
const sampleCatalog = () => ({
  districts: [{ district_id: "D1", district_name: "Ilam" }],
  destinations: [{ destination_id: "DEST1", destination_name: "Ilam" }],
  attractions: [{ attraction_id: "A1", attraction_name: "Garden" }],
  activities: [{ activity_id: "ACT1" }],
  food: [{ food_id: "FOOD1" }],
  experiences: [{ experience_id: "EXP1" }],
  seasonality: [{ seasonality_id: "SEA1" }],
  transportation: [{ dotm_route_id: 17 }],
  accommodations: [{ hotel_id: "HOTEL1" }],
  rooms: [{ room_id: "ROOM1" }],
});

// Tests that syncing a valid catalog bulk-writes all 10 categories first and deletes outdated sync versions last.
test("sync writes every AI catalog category and prunes only after successful writes", async () => {
  // Set up an in-memory spy model to record the exact order of bulkWrite and deleteMany operations.
  const calls = [];
  const countByType = Object.fromEntries(Object.entries(sampleCatalog()).map(([key, rows]) => [key, rows.length]));
  const model = {
    async bulkWrite(operations) { calls.push(["write", operations]); },
    async deleteMany(filter) { calls.push(["prune", filter]); },
    async countDocuments({ catalogType }) { return countByType[catalogType] ?? 0; },
  };
  // Run catalog sync with version tag "version-1" and check that 10 writes happen before 1 final prune.
  const result = await syncTravelCatalog({ catalogModel: model, catalogFetcher: async () => sampleCatalog(), syncVersion: "version-1" });
  assert.equal(result.total, 10);
  assert.equal(Object.keys(result.counts).length, 10);
  assert.equal(calls.length, 11);
  assert.deepEqual(calls.at(-1), ["prune", { syncVersion: { $ne: "version-1" } }]);
  assert.equal(calls[0][1][0].updateOne.filter.sourceId, "D1");
  assert.equal(calls[7][1][0].updateOne.filter.sourceId, "17");
});

// Tests that if the Python AI catalog payload is missing required collections, sync throws an error and leaves existing data untouched.
test("sync does not prune the stored snapshot if fetched catalog is incomplete", async () => {
  let pruned = false;
  const model = {
    async bulkWrite() {},
    async deleteMany() { pruned = true; },
    async countDocuments() { return 0; },
  };
  await assert.rejects(
    syncTravelCatalog({ catalogModel: model, catalogFetcher: async () => ({ districts: [] }) }),
    /missing the 'destinations' collection/,
  );
  assert.equal(pruned, false);
});

// Tests that reading the travel catalog from MongoDB regroups flat documents back into the original 10 category arrays.
test("read reconstructs all catalog arrays from Mongo documents", async () => {
  const rows = Object.entries(sampleCatalog()).flatMap(([catalogType, data]) =>
    data.map((entry) => ({ catalogType, data: entry })),
  );
  const model = { find: () => ({ sort() { return this; }, lean: async () => rows }) };
  const result = await readTravelCatalog({ catalogModel: model });
  assert.deepEqual(result, sampleCatalog());
});
