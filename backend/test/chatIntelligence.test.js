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

const completePreferences = {
  origin: "Kathmandu",
  destination: "Pokhara",
  season: "autumn",
  budget: { amount: 30000, currency: "NPR" },
  duration: { value: 3, unit: "days" },
  travelers: 2,
  interests: ["nature", "culture"],
};

test("a complete itinerary request is generated even if the wording is a question", () => {
  const result = reasonNextStep({ preferences: completePreferences, isGeneralQuestion: true });
  assert.equal(result.status, "READY_FOR_GENERATION");
  assert.equal(result.missingFields.length, 0);
});

test("trip type is not requested when all Express generation fields are present", () => {
  const result = reasonNextStep({ preferences: completePreferences });
  assert.equal(result.status, "READY_FOR_GENERATION");
});

test("the no-LLM response always asks a useful, non-empty question", () => {
  const response = generateAiResponse({ status: "NEED_INFO", preferences: {}, missingFields: ["destination"] });
  assert.match(response, /Kaski.*Kathmandu.*Chitwan.*Lalitpur.*Bhaktapur.*Mustang.*Ilam/);
});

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

test("destination extraction chooses Ilam rather than the stated Kathmandu origin", async () => {
  const analyzed = await analyzeMessage(
    "I will be traveling from Kathmandu to Ilam",
    {},
    { generateText: async () => JSON.stringify({ preferences: { destination: null, origin: null } }) },
  );
  assert.equal(analyzed.preferences.origin, "Kathmandu");
  assert.equal(analyzed.preferences.destination, "Ilam");
});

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

test("baldhunga in illam resolves to Bhaludhunga in Ilam and never falls back to Kathmandu", async () => {
  const analyzed = await analyzeMessage(
    "create itinerary for baldhunga which is in illam for 3 days with 2 people and 35k budget for nature",
    {},
    { generateText: async () => JSON.stringify({ preferences: { destination: "baldhunga" } }) },
  );
  assert.equal(analyzed.preferences.destination, "Bhaludhunga");
  const coords = await getCoordinates("baldhunga");
  assert.ok(coords);
  assert.ok(coords.latitude < 27.2 && coords.longitude > 87.5, "Coordinates must be in Ilam, not Kathmandu");
});

test("explicit K budget, week duration, and friends count override incomplete LLM parsing", async () => {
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
  assert.equal(analyzed.preferences.destination, "Pokhara");
  assert.equal(analyzed.preferences.budget.amount, 50000);
  assert.deepEqual(analyzed.preferences.duration, { value: 7, unit: "days" });
  assert.equal(analyzed.preferences.travelers, 4);
});

test("a group size mentioned after budget is not mistaken for an NPR amount", async () => {
  const result = await analyzeMessage(
    "I want to go to Pokhara with budget of 2 people and I am going with 2 people for 7 days. I like adventure and nature",
    {},
    { generateText: async () => JSON.stringify({ preferences: {
      destination: "Pokhara", budget: { amount: 2, currency: "NPR" }, travelers: 2,
      duration: { value: 7, unit: "days" }, interests: ["adventure", "nature"],
    } }) },
  );
  assert.equal(result.preferences.destination, "Pokhara");
  assert.equal(result.preferences.travelers, 2);
  assert.equal(result.preferences.duration.value, 7);
  assert.equal(result.preferences.budget.amount, null);
  assert.deepEqual(reasonNextStep(result).missingFields, ["budget"]);
});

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

test("why-can't-you follow-up is recognized as a generation failure explanation", () => {
  assert.equal(isGenerationFailureQuestion("why can't you?"), true);
  assert.equal(isGenerationFailureQuestion("why can’t you?"), true);
  assert.equal(isGenerationFailureQuestion("what went wrong?"), true);
  assert.equal(isGenerationFailureQuestion("what attractions are in Pokhara?"), false);
});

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

test("an explicit Ilam destination is retained when the rest of the sentence is conversational", async () => {
  const analyzed = await analyzeMessage(
    "I will be going to Ilam",
    {},
    { generateText: async () => JSON.stringify({ preferences: { destination: null } }) },
  );
  assert.equal(analyzed.preferences.destination, "Ilam");
});

test("agent supplies origin, current season, and duration defaults without asking for them", () => {
  const preferences = applyAgentDefaults({ destination: "Ilam" }, { now: new Date("2026-10-10T10:00:00Z") });
  assert.equal(preferences.origin, "Kathmandu");
  assert.equal(preferences.season, "autumn");
  assert.deepEqual(preferences.duration, { value: 3, unit: "days" });

  const result = reasonNextStep({ preferences });
  assert.deepEqual(result.missingFields, ["budget", "travelers", "interests"]);
  const reply = generateAiResponse(result);
  assert.match(reply, /Ilam/);
  assert.match(reply, /budget/i);
  assert.match(reply, /people/i);
  assert.match(reply, /interested/i);
  assert.doesNotMatch(reply, /where.*start|what season|how many days/i);
});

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

test("deterministic itinerary reply uses only scheduled dataset activities", () => {
  const reply = buildFallbackItineraryMessage(sampleTrip);
  assert.match(reply, /Phewa Lake/);
  assert.match(reply, /A lake in the Pokhara Valley/);
  assert.match(reply, /NPR 12,000/);
  assert.doesNotMatch(reply, /Everest|Boudhanath|restaurant/i);
});

test("empty or malformed LLM itinerary narration falls back to the real schedule", async () => {
  const fallback = buildFallbackItineraryMessage(sampleTrip);
  const empty = await createItineraryNarrative(sampleTrip, { generateText: async () => "" });
  const malformed = await createItineraryNarrative(sampleTrip, { generateText: async () => "not json" });
  assert.equal(empty, fallback);
  assert.equal(malformed, fallback);
});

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
