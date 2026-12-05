// Backend unit tests for the daily activity schedule planner service.
// Verifies how source-backed attraction candidates are balanced across trip days,
// wrapped with simple Breakfast and Dinner slots, and optionally enriched with grounded LLM descriptions.
import test from "node:test";
import assert from "node:assert/strict";
import { buildDailyActivityPlan } from "../services/dailyActivityPlanner.js";

// Helper factory that builds a mock attraction candidate with coordinates, score, and interest tags.
const recommendation = (id, interest, latitude) => ({
  attraction_id: id,
  attraction_name: `Pokhara ${id}`,
  category: interest,
  description: `Source description for ${id}.`,
  matched_interests: [interest],
  score: 1 - latitude / 100,
  latitude,
  longitude: 83.9,
  visit_duration_hours: 2,
});

// Helper that constructs a 3-day mock AI response containing 6 candidate attractions (3 nature, 3 varied).
const makeAiResult = () => {
  const candidates = [
    recommendation("a1", "nature", 28.20),
    recommendation("a2", "adventure", 28.21),
    recommendation("b1", "nature", 28.30),
    recommendation("b2", "culture", 28.31),
    recommendation("c1", "nature", 28.40),
    recommendation("c2", "scenic", 28.41),
  ];
  return {
    activities: { recommendations: candidates },
    final_itinerary: {
      days: [
        { items: [candidates[0]] },
        { items: [candidates[2]] },
        { items: [candidates[4]] },
      ],
    },
  };
};

// Tests that when the LLM is unavailable, each day receives 2 balanced activities, starts with Breakfast, ends with Dinner, and avoids filler items.
test("balances available source activities across the days and omits fake meal/return filler", async () => {
  // Execute the daily planner with a failing mock LLM to trigger deterministic scheduling.
  const plans = await buildDailyActivityPlan(makeAiResult(), { interests: ["nature"], number_of_days: 3 }, {
    generateText: async () => { throw new Error("LLM not configured"); },
  });
  // Verify 2 activities per day, Breakfast/Dinner bookends, no fake Lunch or hotel return items, and source descriptions preserved.
  assert.deepEqual(plans.map((day) => day.schedule.filter((event) => event.kind === "activity").length), [2, 2, 2]);
  assert.ok(plans.every((day) => day.schedule[0].title === "Breakfast"));
  assert.ok(plans.every((day) => day.schedule.at(-1).title === "Dinner"));
  assert.ok(plans.flatMap((day) => day.schedule).every((event) => !/lunch|return to your hotel/i.test(event.title)));
  assert.ok(plans.every((day) => {
    const activities = day.schedule.filter((event) => event.kind === "activity");
    return activities[0].matchesRequestedInterest && activities[1].matchesRequestedInterest === false;
  }));
  assert.ok(plans.flatMap((day) => day.schedule).filter((event) => event.kind === "activity").every((event) => event.description.includes("Source description")));
});

// Tests that when every candidate matches the same interest, the planner still assigns 6 unique attractions evenly across 3 days.
test("fills two source-backed activities per day when there are no non-interest alternatives", async () => {
  // Tag all 6 mock recommendations with the "nature" interest.
  const aiResult = makeAiResult();
  aiResult.activities.recommendations = aiResult.activities.recommendations.map((activity) => ({
    ...activity,
    matched_interests: ["nature"],
  }));
  // Build the 3-day plan without LLM text generation and verify 6 distinct attractions are scheduled.
  const plans = await buildDailyActivityPlan(aiResult, { interests: ["nature"], number_of_days: 3 }, {
    generateText: async () => { throw new Error("LLM not configured"); },
  });
  assert.deepEqual(plans.map((day) => day.schedule.filter((event) => event.kind === "activity").length), [2, 2, 2]);
  assert.equal(new Set(plans.flatMap((day) => day.schedule.filter((event) => event.kind === "activity").map((event) => event.attractionId))).size, 6);
});

// Tests that when an LLM generator is provided, the planner requests JSON output and applies the grounded attraction descriptions.
test("uses the configured LLM to write grounded descriptions for the selected attractions", async () => {
  let called = false;
  // Mock generateText to parse the source records embedded in the prompt and return enriched JSON descriptions.
  const plans = await buildDailyActivityPlan(makeAiResult(), { interests: ["nature"], number_of_days: 3 }, {
    generateText: async (prompt, options) => {
      called = true;
      assert.equal(options.json, true);
      const marker = "Source records: ";
      const records = JSON.parse(prompt.slice(prompt.indexOf(marker) + marker.length));
      return JSON.stringify({ days: records.map((day) => ({
        day: day.day,
        activities: day.activities.map((activity) => ({ id: activity.id, description: `Explore ${activity.name}; ${activity.sourceDescription} Take time to look closely and enjoy this stop.` })),
      })) });
    },
  });
  // Confirm the LLM callback ran and its custom text appears in the final day schedules.
  assert.equal(called, true);
  assert.ok(plans.flatMap((day) => day.schedule).some((event) => event.description.startsWith("Explore Pokhara")));
});
