// Backend unit tests for the SmartTrip AI chat intelligence pipeline.
// Verifies message preference extraction, conversation defaults, next-step reasoning,
// failure explanations, and grounded itinerary narrative generation without hallucinations.
import test from "node:test";
import assert from "node:assert/strict";
import { reasonNextStep, generateAiResponse } from "../services/reasoningEngine.js";
import { applyAgentDefaults, isGenerationFailureQuestion } from "../services/conversationService.js";
import { analyzeMessage } from "../services/messageAnalyzer.js";
import { getCoordinates } from "../services/APIServices/geocodingService.js";
import { buildGenerationFailureMessage } from "../controllers/chatController.js";
import {
  buildFallbackItineraryMessage,
  createItineraryNarrative,
} from "../services/itineraryNarrativeService.js";

// Reusable mock preferences containing every required field for immediate trip generation.
const completePreferences = {
  origin: "Kathmandu",
  destination: "Pokhara",
  season: "autumn",
  budget: { amount: 30000, currency: "NPR" },
  duration: { value: 3, unit: "days" },
  travelers: 2,
  interests: ["nature", "culture"],
};

// Tests that when all required trip preferences are present, the reasoning engine marks the chat ready for generation even if phrased like a question.
test("a complete itinerary request is generated even if the wording is a question", () => {
  const result = reasonNextStep({ preferences: completePreferences, isGeneralQuestion: true });
  assert.equal(result.status, "READY_FOR_GENERATION");
  assert.equal(result.missingFields.length, 0);
});

// Tests that optional fields like trip type do not block generation once the core Express trip fields are supplied.
test("trip type is not requested when all Express generation fields are present", () => {
  const result = reasonNextStep({ preferences: completePreferences });
  assert.equal(result.status, "READY_FOR_GENERATION");
});

// Tests that when the destination is missing and no LLM is used, the fallback reply lists all seven supported districts clearly.
test("the no-LLM response always asks a useful, non-empty question", () => {
  const response = generateAiResponse({ status: "NEED_INFO", preferences: {}, missingFields: ["destination"] });
  assert.match(response, /Kaski.*Kathmandu.*Chitwan.*Lalitpur.*Bhaktapur.*Mustang.*Ilam/);
});

// Tests that if the user explicitly names Pokhara, the message analyzer keeps Pokhara instead of letting a mocked LLM overwrite it with Kaski district.
test("LLM extraction preserves a named supported city used by route lookup", async () => {
  const analyzed = await analyzeMessage(
    "Plan 3 days in Pokhara from Kathmandu with 2 travelers, NPR 30,000, nature and culture in autumn",
    {},
    {
      generateText: async () => JSON.stringify({
        preferences: {
          origin: "Kathmandu", destination: "Kaski", season: "autumn",
          budget: { amount: 30000, currency: "NPR" },
          duration: { value: 3, unit: "days" }, travelers: 2, interests: ["nature", "culture"],
        },
      }),
    },
  );
  assert.equal(analyzed.preferences.destination, "Pokhara");
});

// Tests that "from Kathmandu to Ilam" correctly assigns Kathmandu as the origin and Ilam as the destination even when the LLM returns nulls.
test("destination extraction chooses Ilam rather than the stated Kathmandu origin", async () => {
  const analyzed = await analyzeMessage(
    "I will be traveling from Kathmandu to Ilam",
    {},
    { generateText: async () => JSON.stringify({ preferences: { destination: null, origin: null } }) },
  );
  assert.equal(analyzed.preferences.origin, "Kathmandu");
  assert.equal(analyzed.preferences.destination, "Ilam");
});

// Tests that sub-district landmarks like Annapurna Base Camp are preserved alongside shorthand budgets like 45k, duration, and traveler count.
test("destination extraction recognizes Annapurna Base Camp and sub-district places inside trained districts", async () => {
  const analyzed = await analyzeMessage(
    "I want to plan a trip from Kathmandu to Annapurna Base Camp for 4 days with 2 people and 45k budget for hiking and nature",
    {},
    { generateText: async () => JSON.stringify({ preferences: { destination: "Kaski", origin: "Kathmandu" } }) },
  );
  assert.equal(analyzed.preferences.origin, "Kathmandu");
  assert.equal(analyzed.preferences.destination, "Annapurna Base Camp");
  assert.equal(analyzed.preferences.duration.value, 4);
  assert.equal(analyzed.preferences.travelers, 2);
  assert.equal(analyzed.preferences.budget.amount, 45000);
});

// Tests spelling normalization and geocoding for "baldhunga" in Ilam so it resolves to Bhaludhunga with eastern Nepal coordinates.
test("baldhunga in illam resolves to Bhaludhunga in Ilam and never falls back to Kathmandu", async () => {
  // Run message analysis with a misspelled place name and mocked LLM output.
  const analyzed = await analyzeMessage(
    "create itinerary for baldhunga which is in illam for 3 days with 2 people and 35k budget for nature",
    {},
    { generateText: async () => JSON.stringify({ preferences: { destination: "baldhunga" } }) },
  );
  // Confirm normalized destination name and verify geocoded latitude and longitude belong to Ilam.
  assert.equal(analyzed.preferences.destination, "Bhaludhunga");
  const coords = await getCoordinates("baldhunga");
  assert.ok(coords);
  assert.ok(coords.latitude < 27.2 && coords.longitude > 87.5, "Coordinates must be in Ilam, not Kathmandu");
});

// Tests deterministic rule overrides when the LLM misreads "50K" as 50 and misses "for a week" and group count.
test("explicit K budget, week duration, and friends count override incomplete LLM parsing", async () => {
  // Provide a conversational prompt with shorthand 50K budget, a week duration, and 4 travelers.
  const message = "hey so i wanted to go to pokhara with my friends for a week to explore the nature and culture with approx 50K budget and 4 of them";
  const analyzed = await analyzeMessage(message, {}, {
    generateText: async () => JSON.stringify({
      preferences: {
        destination: "Pokhara",
        budget: { amount: 50, currency: "NPR" },
        duration: { value: null, unit: "days" },
        travelers: null,
        interests: ["nature", "culture"],
      },
    }),
  });
  // Verify deterministic rules fix budget to 50000, duration to 7 days, and travelers to 4.
  assert.equal(analyzed.preferences.destination, "Pokhara");
  assert.equal(analyzed.preferences.budget.amount, 50000);
  assert.deepEqual(analyzed.preferences.duration, { value: 7, unit: "days" });
  assert.equal(analyzed.preferences.travelers, 4);
});

// Tests that saying "budget of 2 people" does not trick the analyzer into setting NPR 2 as the trip budget.
test("a group size mentioned after budget is not mistaken for an NPR amount", async () => {
  // Simulate an LLM mistakenly extracting 2 as the NPR budget from an awkward user sentence.
  const result = await analyzeMessage(
    "I want to go to Pokhara with budget of 2 people and I am going with 2 people for 7 days. I like adventure and nature",
    {},
    { generateText: async () => JSON.stringify({ preferences: {
      destination: "Pokhara", budget: { amount: 2, currency: "NPR" }, travelers: 2,
      duration: { value: 7, unit: "days" }, interests: ["adventure", "nature"],
    } }) },
  );
  // Confirm the invalid NPR 2 budget is cleared to null so the reasoning engine still asks for budget.
  assert.equal(result.preferences.destination, "Pokhara");
  assert.equal(result.preferences.travelers, 2);
  assert.equal(result.preferences.duration.value, 7);
  assert.equal(result.preferences.budget.amount, null);
  assert.deepEqual(reasonNextStep(result).missingFields, ["budget"]);
});

// Tests that "with my 2 friends" calculates 3 total travelers (user plus 2 friends) and overrides false general-question classification.
test("the Lalitpur week request extracts the traveler plus two friends and remains a trip request", async () => {
  const analyzed = await analyzeMessage(
    "hey i want to visit lalitpur for a week with my 2 friends enjyoing the adventure and foods with budget of 35K",
    {},
    { generateText: async () => JSON.stringify({ isGeneralQuestion: true, userIntent: "questioning" }) },
  );
  assert.equal(analyzed.preferences.destination, "Lalitpur");
  assert.equal(analyzed.preferences.duration.value, 7);
  assert.equal(analyzed.preferences.travelers, 3);
  assert.equal(analyzed.preferences.budget.amount, 35000);
  assert.deepEqual(analyzed.preferences.interests, ["adventure", "food"]);
  assert.equal(analyzed.isGeneralQuestion, false);
  assert.equal(analyzed.userIntent, "planning");
});

// Tests that a plain number like 50000 after the word "budget" is extracted accurately even with an empty LLM response.
test("a plain number explicitly labeled as a budget is retained with duration and group size", async () => {
  const analyzed = await analyzeMessage(
    "hey I want to go to pokhara with budget of 50000 with 3 people for 7 days",
    {},
    { generateText: async () => JSON.stringify({ preferences: {} }) },
  );
  assert.equal(analyzed.preferences.destination, "Pokhara");
  assert.equal(analyzed.preferences.budget.amount, 50000);
  assert.equal(analyzed.preferences.travelers, 3);
  assert.equal(analyzed.preferences.duration.value, 7);
});

// Tests multi-turn conversation memory where a short follow-up message merges new budget and interests into existing saved preferences.
test("budget and interests in a follow-up merge with the saved Pokhara trip details", async () => {
  const analyzed = await analyzeMessage(
    "50K and nature and culture",
    {
      destination: "Pokhara",
      duration: { value: 7, unit: "days" },
      travelers: 3,
    },
    { generateText: async () => JSON.stringify({ preferences: {} }) },
  );
  assert.equal(analyzed.preferences.destination, "Pokhara");
  assert.equal(analyzed.preferences.budget.amount, 50000);
  assert.equal(analyzed.preferences.travelers, 3);
  assert.equal(analyzed.preferences.duration.value, 7);
  assert.deepEqual(analyzed.preferences.interests, ["nature", "culture"]);
});

// Tests helper detection for follow-up questions asking why trip generation failed, while ignoring normal sightseeing questions.
test("why-can't-you follow-up is recognized as a generation failure explanation", () => {
  assert.equal(isGenerationFailureQuestion("why can't you?"), true);
  assert.equal(isGenerationFailureQuestion("why can’t you?"), true);
  assert.equal(isGenerationFailureQuestion("what went wrong?"), true);
  assert.equal(isGenerationFailureQuestion("what attractions are in Pokhara?"), false);
});

// Tests that a short retry prompt like "can you try" keeps planning intent when complete trip preferences are already saved.
test("a short try-again request reuses complete itinerary details", async () => {
  const analyzed = await analyzeMessage("can you try", completePreferences, {
    generateText: async () => JSON.stringify({
      preferences: completePreferences,
      isGeneralQuestion: true,
      userIntent: "questioning",
    }),
  });
  assert.equal(analyzed.isGeneralQuestion, false);
  assert.equal(analyzed.userIntent, "planning");
});

// Tests that a 422 fixed-cost budget error produces a helpful explanation mentioning the user's days, travelers, and NPR budget.
test("a fixed-cost budget rejection explains the constraint using the parsed trip details", () => {
  const message = buildGenerationFailureMessage(
    { message: "Source-backed fixed trip costs exceed the available budget.", statusCode: 422 },
    {
      destination: "Pokhara",
      duration: { value: 7, unit: "days" },
      travelers: 4,
      budget: { amount: 50000, currency: "NPR" },
    },
  );
  assert.match(message, /7 days/);
  assert.match(message, /4 travelers/);
  assert.match(message, /NPR 50,000/);
  assert.match(message, /fixed cost estimates/);
});

// Tests that a simple conversational statement naming Ilam still extracts Ilam when the LLM returns null.
test("an explicit Ilam destination is retained when the rest of the sentence is conversational", async () => {
  const analyzed = await analyzeMessage(
    "I will be going to Ilam",
    {},
    { generateText: async () => JSON.stringify({ preferences: { destination: null } }) },
  );
  assert.equal(analyzed.preferences.destination, "Ilam");
});

// Tests that applyAgentDefaults fills in Kathmandu origin, current date season, and 3-day duration so the bot only asks for missing core fields.
test("agent supplies origin, current season, and duration defaults without asking for them", () => {
  // Apply defaults using an October date so the inferred season is autumn.
  const preferences = applyAgentDefaults({ destination: "Ilam" }, { now: new Date("2026-10-10T10:00:00Z") });
  assert.equal(preferences.origin, "Kathmandu");
  assert.equal(preferences.season, "autumn");
  assert.deepEqual(preferences.duration, { value: 3, unit: "days" });

  // Verify the reasoning engine only requests budget, travelers, and interests in its follow-up prompt.
  const result = reasonNextStep({ preferences });
  assert.deepEqual(result.missingFields, ["budget", "travelers", "interests"]);
  const reply = generateAiResponse(result);
  assert.match(reply, /Ilam/);
  assert.match(reply, /budget/i);
  assert.match(reply, /people/i);
  assert.match(reply, /interested/i);
  assert.doesNotMatch(reply, /where.*start|what season|how many days/i);
});

// Minimal mock trip document with one scheduled dataset attraction for testing itinerary narration.
const sampleTrip = {
  destination: "Pokhara",
  totalDays: 1,
  estimatedBudget: 12000,
  days: [{
    day: 1,
    activities: [{
      attractionId: "A001",
      title: "Phewa Lake",
      description: "A lake in the Pokhara Valley.",
      startTime: "09:00",
      endTime: "11:00",
      visitDurationHours: 2,
    }],
  }],
};

// Tests that the deterministic fallback narrator describes only the scheduled attraction and budget without inventing unscheduled places.
test("deterministic itinerary reply uses only scheduled dataset activities", () => {
  const reply = buildFallbackItineraryMessage(sampleTrip);
  assert.match(reply, /Phewa Lake/);
  assert.match(reply, /A lake in the Pokhara Valley/);
  assert.match(reply, /NPR 12,000/);
  assert.doesNotMatch(reply, /Everest|Boudhanath|restaurant/i);
});

// Tests that when the LLM returns an empty string or invalid JSON, narration safely falls back to the deterministic schedule message.
test("empty or malformed LLM itinerary narration falls back to the real schedule", async () => {
  const fallback = buildFallbackItineraryMessage(sampleTrip);
  const empty = await createItineraryNarrative(sampleTrip, { generateText: async () => "" });
  const malformed = await createItineraryNarrative(sampleTrip, { generateText: async () => "not json" });
  assert.equal(empty, fallback);
  assert.equal(malformed, fallback);
});

// Tests that valid JSON narration from the LLM is rendered when its day entries match the scheduled trip days.
test("valid LLM narration is accepted only when it covers the existing days", async () => {
  const narrative = await createItineraryNarrative(sampleTrip, {
    generateText: async () => JSON.stringify({
      intro: "Let’s explore Pokhara at an easy pace.",
      days: [{ day: 1, narrative: "Begin at Phewa Lake, following the scheduled morning visit." }],
    }),
  });
  assert.match(narrative, /Let’s explore Pokhara/);
  assert.match(narrative, /Day 1/);
});
