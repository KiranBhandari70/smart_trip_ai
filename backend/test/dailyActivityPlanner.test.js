import test from "node:test";
import assert from "node:assert/strict";
import { buildDailyActivityPlan } from "../services/dailyActivityPlanner.js";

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

test("balances available source activities across the days and omits fake meal/return filler", async () => {
  const plans = await buildDailyActivityPlan(makeAiResult(), { interests: ["nature"], number_of_days: 3 }, {
    generateText: async () => { throw new Error("LLM not configured"); },
  });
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

test("fills two source-backed activities per day when there are no non-interest alternatives", async () => {
  const aiResult = makeAiResult();
  aiResult.activities.recommendations = aiResult.activities.recommendations.map((activity) => ({
    ...activity,
    matched_interests: ["nature"],
  }));
  const plans = await buildDailyActivityPlan(aiResult, { interests: ["nature"], number_of_days: 3 }, {
    generateText: async () => { throw new Error("LLM not configured"); },
  });
  assert.deepEqual(plans.map((day) => day.schedule.filter((event) => event.kind === "activity").length), [2, 2, 2]);
  assert.equal(new Set(plans.flatMap((day) => day.schedule.filter((event) => event.kind === "activity").map((event) => event.attractionId))).size, 6);
});

test("uses the configured LLM to write grounded descriptions for the selected attractions", async () => {
  let called = false;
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
  assert.equal(called, true);
  assert.ok(plans.flatMap((day) => day.schedule).some((event) => event.description.startsWith("Explore Pokhara")));
});
