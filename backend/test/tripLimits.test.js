// Backend unit tests for SmartTrip duration and budget guardrails.
// Verifies minimum budget thresholds, the 30-day maximum trip duration rule,
// the 125% flexible budget ceiling during enrichment, and friendly chat recovery messages.
import test from "node:test";
import assert from "node:assert/strict";
import {
  BUDGET_TOO_LOW_CODE,
  TRIP_TOO_LONG_CODE,
  isBudgetTooLow,
  maxAllowedBudget,
  minimumBudgetFor,
} from "../utils/tripLimits.js";
import { validateTripRequest, mapAiResultToTrip } from "../services/tripGenerationService.js";
import { enrichTripWithAiModels } from "../services/itineraryEnrichmentService.js";
import { checkTripLimits, applyAgentDefaults } from "../services/conversationService.js";
import { analyzeMessage } from "../services/messageAnalyzer.js";
import { buildGenerationFailureMessage } from "../controllers/chatController.js";

// Helper returning a valid baseline trip request that individual tests can override.
const baseRequest = (overrides = {}) => ({
  origin: "Kathmandu",
  destination: "Pokhara",
  season: "autumn",
  number_of_days: 3,
  travelers: 2,
  budget: 50000,
  interests: ["nature"],
  ...overrides,
});

// Helper that constructs a mapped Trip document and request payload with 3 mock activities per day.
const buildTrip = ({ budget = 50000, days = 3, travelers = 2 } = {}) => {
  const payload = {
    origin: "Kathmandu",
    destination: "Pokhara",
    season: "autumn",
    number_of_days: days,
    travelers,
    budget,
    interests: ["nature"],
  };
  const itemsFor = (day) => [
    { attraction_id: `A${day}1`, attraction_name: `Spot ${day}-1`, start_time: "9:00 AM", end_time: "10:30 AM", latitude: 28.2, longitude: 83.95, category: "Nature" },
    { attraction_id: `A${day}2`, attraction_name: `Spot ${day}-2`, start_time: "11:00 AM", end_time: "12:30 PM", latitude: 28.21, longitude: 83.96, category: "Museum" },
    { attraction_id: `A${day}3`, attraction_name: `Spot ${day}-3`, start_time: "2:00 PM", end_time: "3:30 PM", latitude: 28.22, longitude: 83.97, category: "Viewpoint" },
  ];
  const aiResult = {
    accommodation: { hotel_name: "Lakeside Hotel", rooms: 1, nights: days - 1, price_per_night_npr: 3000 },
    transportation: { origin: "Kathmandu", destination: "Pokhara", total_distance_km: 200, total_fare_npr: 1000, fare_available: true },
    final_itinerary: {
      destination: "Pokhara",
      duration_days: days,
      days: Array.from({ length: days }, (_, i) => ({ day: i + 1, items: itemsFor(i + 1) })),
    },
    budget_optimization: {
      baseline_budget: { total: 1000 },
      optimized_budget: { total: 1000 },
    },
    activities: { recommendations: [] },
  };
  return { tripDoc: mapAiResultToTrip(aiResult, payload, "user-1"), payload };
};

// Helper generating high luxury LLM pricing JSON to test how enrichment caps or rejects expensive estimates.
const luxuryPricing = (activityIds) => JSON.stringify({
  accommodation: { price_per_night_npr: 25000, tier: "luxury" },
  transport: { one_way_fare_per_person_npr: 1500, local_transport_per_person_per_day_npr: 2500 },
  food: { cost_per_person_per_day_npr: 6000 },
  miscellaneous: { cost_per_person_per_day_npr: 2000 },
  activityPrices: activityIds.map((id) => ({ attractionId: id, estimatedCostNpr: 3000 })),
  localFoodPrices: [],
});

// Helper listing all mock attraction IDs across the given number of days.
const allIds = (days) => Array.from({ length: days }, (_, d) => [1, 2, 3].map((n) => `A${d + 1}${n}`)).flat();

// Tests that maxAllowedBudget returns 125% of a positive budget and null for zero.
test("budget cap is 125% of the requested budget", () => {
  assert.equal(maxAllowedBudget(50000), 62500);
  assert.equal(maxAllowedBudget(0), null);
});

// Tests that minimum budget validation scales properly with both duration and traveler count.
test("unrealistically low budgets are detected relative to trip size", () => {
  assert.equal(isBudgetTooLow(250, 1, 1), true);
  assert.equal(isBudgetTooLow(2500, 2, 1), true);
  assert.equal(isBudgetTooLow(10000, 5, 4), true);
  assert.equal(isBudgetTooLow(10000, 3, 1), false);
  assert.equal(isBudgetTooLow(50000, 3, 2), false);
  assert.ok(minimumBudgetFor(5, 4) >= 50000);
});

// Tests that trips exceeding 30 days fail request validation with HTTP 422, while a 30-day trip passes.
test("validateTripRequest rejects trips longer than a month with a friendly 422", () => {
  assert.throws(() => validateTripRequest(baseRequest({ number_of_days: 45 })), (error) =>
    error.statusCode === 422 && error.code === TRIP_TOO_LONG_CODE && /up to 30 days/.test(error.message));
  assert.doesNotThrow(() => validateTripRequest(baseRequest({ number_of_days: 30, budget: 200000 })));
});

// Tests that an impossibly low budget fails request validation with HTTP 422 and BUDGET_TOO_LOW_CODE.
test("validateTripRequest rejects unrealistically low budgets with a friendly 422", () => {
  assert.throws(() => validateTripRequest(baseRequest({ budget: 2500 })), (error) =>
    error.statusCode === 422 && error.code === BUDGET_TOO_LOW_CODE && /too tight/.test(error.message));
});

// Tests that chat limit checks reset only the invalid duration or budget field so the user can give a new value.
test("chat limits reply sweetly and clear the offending preference", () => {
  const tooLong = checkTripLimits({ duration: { value: 60, unit: "days" }, budget: { amount: 100000 }, travelers: 2 });
  assert.equal(tooLong.status, "TRIP_TOO_LONG");
  assert.equal(tooLong.preferences.duration.value, null);

  const tooLow = checkTripLimits({ duration: { value: 3, unit: "days" }, budget: { amount: 250 }, travelers: 2 });
  assert.equal(tooLow.status, "BUDGET_TOO_LOW");
  assert.equal(tooLow.preferences.budget.amount, null);
  assert.match(tooLow.aiReply, /try again/i);

  assert.equal(checkTripLimits({ duration: { value: 3 }, budget: { amount: 50000 }, travelers: 2 }), null);
});

// Tests that friendly limit error messages are returned verbatim by the chat controller failure formatter.
test("generation failure message passes limit errors through unchanged", () => {
  const error = Object.assign(new Error("sweet message"), { code: BUDGET_TOO_LOW_CODE, statusCode: 422 });
  assert.equal(buildGenerationFailureMessage(error, {}), "sweet message");
});

// Tests that when budget is tight, flexible daily allowances scale down to fit within 125% of budget without altering verified hotel or bus fares.
test("flexible daily allowances are fitted to at most 125% of budget while preserving verified hotel and DoTM fares", async () => {
  // Build a 3-day trip for 2 travelers on a tight NPR 16,000 budget (125% cap is NPR 20,000).
  const { tripDoc, payload } = buildTrip({ budget: 16000, days: 3, travelers: 2 });
  let calls = 0;
  await enrichTripWithAiModels(tripDoc, payload, {
    generateResult: async () => {
      calls += 1;
      return { provider: "test", model: "unused", text: "{}" };
    },
  });
  // Confirm LLM was skipped, total estimate stays under 20,000, verified prices remain intact, and category totals add up.
  assert.equal(calls, 0, "LLM is not called for pricing when days already have 3 activities");
  assert.ok(tripDoc.estimatedBudget <= 20000, `estimate ${tripDoc.estimatedBudget} exceeds 125% cap`);
  assert.equal(tripDoc.aiResult.accommodation.price_per_night_npr, 3000, "verified hotel price preserved");
  assert.equal(tripDoc.aiResult.transportation.total_fare_npr, 1000, "verified transport fare preserved");
  const b = tripDoc.budgetBreakdown;
  assert.equal(b.total, b.accommodation + b.food + b.transport + b.attractions + b.miscellaneous);
  const activitySum = tripDoc.days.flatMap((d) => d.activities).reduce((s, a) => s + a.estimatedCost, 0);
  assert.equal(b.attractions, activitySum * 2);
});

// Tests that when the user has a generous budget, enrichment keeps normal dataset hotel rates and stays well within budget.
test("estimates under budget are left untouched", async () => {
  const { tripDoc, payload } = buildTrip({ budget: 200000, days: 3, travelers: 2 });
  await enrichTripWithAiModels(tripDoc, payload, {
    generateResult: async () => ({ provider: "test", model: "luxury", text: luxuryPricing(allIds(3)) }),
  });
  assert.equal(tripDoc.aiResult.accommodation.price_per_night_npr, 3000);
  assert.ok(tripDoc.estimatedBudget <= 200000);
});

// Tests that enrichment throws a 422 BUDGET_TOO_LOW error when even minimum floor allowances exceed 125% of the requested budget.
test("enrichment throws friendly BUDGET_TOO_LOW when even floor prices exceed 125% cap", async () => {
  const { tripDoc, payload } = buildTrip({ budget: 10000, days: 5, travelers: 4 });
  await assert.rejects(
    () => enrichTripWithAiModels(tripDoc, payload, {
      generateResult: async () => ({ provider: "test", model: "luxury", text: luxuryPricing(allIds(5)) }),
    }),
    (error) => error.statusCode === 422 && error.code === BUDGET_TOO_LOW_CODE && /too tight/i.test(error.message),
  );
});

// Tests that multi-month or 45-day chat prompts keep their parsed day counts through applyAgentDefaults so checkTripLimits flags them.
test("chat duration parsing preserves >30 days through applyAgentDefaults so checkTripLimits catches it", async () => {
  for (const phrase of ["Plan a 2 months trip to Pokhara", "Plan a 45 days trip to Pokhara"]) {
    const analyzed = await analyzeMessage(phrase, {}, {
      generateText: async () => { throw new Error("skip llm"); },
    });
    const defaulted = applyAgentDefaults(analyzed.preferences);
    const limit = checkTripLimits(defaulted);
    assert.equal(limit?.status, "TRIP_TOO_LONG", `expected TRIP_TOO_LONG for "${phrase}"`);
    assert.match(limit.aiReply, /up to 30 days/i);
  }
});
