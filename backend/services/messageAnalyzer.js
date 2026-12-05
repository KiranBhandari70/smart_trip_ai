// This service performs Natural Language Understanding (NLU) on user chat messages in Smart Trip AI.
// It combines fast deterministic regex parsing with LLM extraction to pull out destination, origin,
// NPR budget, trip duration, traveler count, season, interests, and whether the user is asking a question or planning a trip.

import { generateAssistantText } from "./llmService.js";
import { extractSupportedDestination, TRAINED_DISTRICTS, TRAINED_DISTRICT_NAMES } from "../data/trainedDistricts.js";

// Converts a Mongoose subdocument or arbitrary value into a plain JavaScript object.
const plainObject = (value) => {
  if (value && typeof value.toObject === "function") return value.toObject();
  return value && typeof value === "object" && !Array.isArray(value) ? value : {};
};

// Returns the newly extracted value when present, or preserves the previously saved value so memory is never wiped by null.
const keepExistingWhenMissing = (next, previous) =>
  next === undefined || next === null || next === "" ? previous : next;

// Detects phrases like "budget for 3 people" so the number 3 is not mistakenly parsed as an NPR 3 budget.
const isBudgetTravelerCountPhrase = (message) =>
  /\b(?:budget|spend|cost|price)\b(?:\s+(?:of|is|around|about|approximately|approx\.?|for)\s*)[\d,]+(?:\.\d+)?\s*(?:people|persons|travelers|travellers|adults)\b/i
    .test(String(message));

// Merges newly extracted trip details on top of existing conversation preferences without overwriting known values with empty ones.
const mergePreferences = (extracted, current) => {
  const old = plainObject(current);
  const next = plainObject(extracted);
  const oldBudget = plainObject(old.budget);
  const newBudget = plainObject(next.budget);
  const oldDuration = plainObject(old.duration);
  const newDuration = plainObject(next.duration);

  return {
    ...old,
    ...next,
    origin: keepExistingWhenMissing(next.origin, old.origin) ?? null,
    destination: keepExistingWhenMissing(next.destination, old.destination) ?? null,
    season: keepExistingWhenMissing(next.season, old.season) ?? null,
    travelers: keepExistingWhenMissing(next.travelers, old.travelers) ?? null,
    travelType: keepExistingWhenMissing(next.travelType, old.travelType) ?? null,
    lat: keepExistingWhenMissing(next.lat, old.lat) ?? null,
    lon: keepExistingWhenMissing(next.lon, old.lon) ?? null,
    budget: {
      ...oldBudget,
      ...newBudget,
      amount: keepExistingWhenMissing(newBudget.amount, oldBudget.amount) ?? null,
      currency: "NPR",
    },
    duration: {
      ...oldDuration,
      ...newDuration,
      value: keepExistingWhenMissing(newDuration.value, oldDuration.value) ?? null,
      unit: "days",
    },
    interests: Array.isArray(next.interests) && next.interests.length
      ? next.interests.filter((value) => typeof value === "string" && value.trim()).map((value) => value.trim())
      : Array.isArray(old.interests) ? old.interests : [],
  };
};

// Extracts a numeric NPR budget from phrases like "budget is 25,000", "NPR 30k", or "Rs. 15000".
const parseBudget = (message) => {
  const contextual = message.match(
    /\b(?:budget|spend|cost|price)\b(?:\s+(?:of|is|around|about|approximately|approx\.?))?\s*(?:[:=]\s*)?(?:npr|rs\.?|rupees?)?\s*([\d,]+(?:\.\d+)?)\s*(k)?\b/i,
  );
  const budgetCountsPeople = isBudgetTravelerCountPhrase(message);
  if (contextual && !budgetCountsPeople) {
    const amount = Number(contextual[1].replaceAll(",", ""));
    return Number.isFinite(amount) ? amount * (contextual[2] ? 1000 : 1) : null;
  }
  const match = message.match(/(?:npr|rs\.?|rupees?)\s*([\d,]+(?:\.\d+)?)\s*(k)?\b|\b([\d,]+(?:\.\d+)?)(\s*k)\b/i);
  if (!match) return null;
  const amount = Number((match[1] ?? match[3]).replaceAll(",", ""));
  return Number.isFinite(amount) ? amount * ((match[2] ?? match[4]) ? 1000 : 1) : null;
};

// Lookup table mapping English number words ("one" through "thirty") to integer counts.
const WORD_NUMBERS = {
  one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7,
  eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, thirteen: 13,
  fourteen: 14, fifteen: 15, twenty: 20, thirty: 30,
};

// Converts either a numeric digit string or a word number like "five" into a positive number.
const parseCountToken = (token) => {
  if (!token) return null;
  const lower = String(token).trim().toLowerCase();
  if (WORD_NUMBERS[lower]) return WORD_NUMBERS[lower];
  const num = Number(lower);
  return Number.isFinite(num) && num > 0 ? num : null;
};

// Parses trip length expressions in months, weeks, or days and converts them into `{ value, unit: "days" }`.
const parseDuration = (message) => {
  const text = message.toLowerCase();
  const month = text.match(/\b(?:(\d+|one|two|three)\s*-?\s*months?|a\s+month)\b/i);
  if (month) return { value: (parseCountToken(month[1]) ?? 1) * 30, unit: "days" };
  const week = text.match(/\b(?:(\d+|one|two|three|four)\s*-?\s*weeks?|a\s+week)\b/i);
  if (week) return { value: (parseCountToken(week[1]) ?? 1) * 7, unit: "days" };
  const days = text.match(
    /\b(\d{1,3}|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|twenty|thirty)\s*-?\s*days?\b/i,
  );
  if (days) {
    const val = parseCountToken(days[1]);
    if (val !== null) return { value: val, unit: "days" };
  }
  return null;
};

// Checks whether the user's message explicitly asks the assistant to build, plan, or generate a trip itinerary.
const isExplicitItineraryRequest = (text) =>
  /^(?:please\s+)?(?:plan|create|generate|build|make|design)\b[\s\S]{0,100}\b(?:itinerary|trip|travel plan|schedule|\d+\s+days?)\b/i.test(text.trim()) ||
  /\b(?:create|generate|build|make|plan)\b[\s\S]{0,80}\b(?:itinerary|trip|travel plan|schedule|\d+\s+days?)\b/i.test(text) ||
  /\b(?:can you|could you|would you|help me|please|i want you to|i want to)\b[\s\S]{0,80}\b(?:plan|create|generate|build|make)\b/i.test(text);

// Checks whether the user is asking the AI to retry or regenerate the itinerary.
const isItineraryRetry = (text = "") =>
  /\b(?:can|could|would) you (?:please )?(?:try|retry|generate it|make it|do it)\b|\b(?:try again|retry|regenerate it|make the itinerary)\b/i
    .test(String(text).trim());

// Returns true when all four core trip fields (destination, positive budget, travelers, and at least one interest) are present.
export const hasCompleteTripPreferences = (preferences = {}) =>
  Boolean(preferences.destination && Number(preferences.budget?.amount) > 0 &&
    Number(preferences.travelers) > 0 && Array.isArray(preferences.interests) && preferences.interests.length);

// Identifies pure catalog lookup questions (such as "what places are in Pokhara?") that do not mention trip-planning parameters.
const isCatalogOnlyQuestion = (text = "") => {
  const trimmed = String(text).trim();
  if (!/^(?:what|which|where|list|show|tell me|recommend|suggest|describe|explain)\b/i.test(trimmed)) {
    return false;
  }
  return !/\b(?:itinerary|schedule|plan a|create|generate|budget|npr|rs\.?|people|travelers|travellers|\d+\s+days?)\b/i.test(trimmed);
};

// Determines whether a user message should trigger itinerary generation rather than a conversational Q&A answer.
export const isTripGenerationRequest = (message = "", preferences = {}) => {
  const text = String(message);
  if (isItineraryRetry(text) && hasCompleteTripPreferences(preferences)) return true;
  if (isExplicitItineraryRequest(text)) return true;
  if (!hasCompleteTripPreferences(preferences)) return false;
  return !isCatalogOnlyQuestion(text);
};

// Detects informational questions about destinations, districts, or attractions when the user is not explicitly requesting a trip plan.
export const isInformationalTravelQuestion = (message = "") => {
  const text = String(message).trim();
  if (isItineraryRetry(text)) return false;
  const asksForInformation = text.includes("?") ||
    /^\s*(?:what|which|where|when|how|why|who|whose|is|are|do|does|can|could|would|should)\b/i.test(text) ||
    /\b(?:tell me|show me|list|recommend|suggest|describe|compare|explain|i want to know|what about|find)\b/i.test(text) ||
    /\b(?:all|available|supported|trained|list|show|name|give me)\b[\s\S]{0,80}\b(?:destinations?|districts?|attractions?|places to visit|things to do|activities)\b/i.test(text) ||
    /\b(?:top|best|popular|famous|must see|must-see)\b[\s\S]{0,70}\b(?:destinations?|districts?|attractions?|places to visit|things to do|activities)\b/i.test(text) ||
    /\b(?:destinations?|districts?|attractions?|places to visit|things to do|activities)\b[\s\S]{0,40}\b(?:in|at|near|around|across|of)\b/i.test(text) ||
    /^\s*(?:destinations?|districts?|attractions?|places to visit|things to do|activities)\s*$/i.test(text);
  return asksForInformation && !isExplicitItineraryRequest(text);
};

// Runs fast rule-based regex extraction for destination, origin, duration, travelers, budget, season, and interests as a reliable baseline.
const deterministicExtraction = (message, currentPreferences) => {
  const text = message.toLowerCase();
  const preferences = plainObject(currentPreferences);
  const changes = {};
  const placeMention = extractSupportedDestination(message);
  if (placeMention) changes.destination = placeMention;

  const origin = message.match(/\bfrom\s+([a-z][a-z .'-]+?)(?=\s+(?:to|for|in|during|with)\b|[,.;]|$)/i);
  if (origin) changes.origin = origin[1].trim();

  const duration = parseDuration(text);
  if (duration) changes.duration = duration;
  // Parse traveler counts including "2 people", "3 of us", or "with 2 friends" (+1 for the speaker).
  const travelers = text.match(/\b(\d{1,2})\s+(?:people|persons|travelers|travellers|adults)\b|\b(\d{1,2})\s+of\s+(?:us|them)\b/i);
  const friends = text.match(/\b(?:with\s+(?:my\s+)?|me\s+and\s+)(\d{1,2})\s+friends?\b/i);
  if (travelers) changes.travelers = Number(travelers[1] ?? travelers[2]);
  else if (friends) changes.travelers = Number(friends[1]) + 1;
  const budget = parseBudget(text);
  if (budget !== null) changes.budget = { amount: budget, currency: "NPR" };

  const season = ["spring", "summer", "autumn", "fall", "winter", "monsoon"].find((word) =>
    new RegExp(`\\b${word}\\b`, "i").test(text),
  );
  if (season) changes.season = season === "fall" ? "autumn" : season;

  const knownInterests = ["nature", "culture", "adventure", "food", "history", "wildlife", "trekking", "hiking", "photography", "relaxation"];
  const interests = knownInterests.filter((interest) => text.includes(interest));
  if (interests.length) changes.interests = interests;

  const merged = mergePreferences(changes, preferences);
  const informationalQuestion = isInformationalTravelQuestion(message);
  const greeting = /^(?:hi|hello|hey|good morning|good afternoon|good evening)\b/i.test(text.trim());
  return {
    preferences: merged,
    explicitChanges: changes,
    isGeneralQuestion: informationalQuestion,
    questionTopic: null,
    userIntent: informationalQuestion ? "questioning" : Object.keys(changes).length ? "planning" : greeting ? "greeting" : "planning",
  };
};

// Analyzes a user chat message using deterministic rules plus LLM JSON extraction, returning merged preferences and user intent.
export const analyzeMessage = async (userInput, currentPreferences = {}, { generateText = generateAssistantText } = {}) => {
  // Run rule-based extraction first so general questions can skip the LLM call and deterministic values act as a safety net.
  const fallback = deterministicExtraction(userInput, currentPreferences);
  const retryReady = isItineraryRetry(userInput) && hasCompleteTripPreferences(fallback.preferences);
  const explicitCompletePlan = hasCompleteTripPreferences(fallback.preferences) &&
    ["destination", "budget", "travelers", "interests"].filter((field) =>
      Object.hasOwn(fallback.explicitChanges, field),
    ).length >= 3;
  const shouldGenerate = retryReady || explicitCompletePlan ||
    isTripGenerationRequest(userInput, fallback.preferences);
  if (fallback.isGeneralQuestion && !shouldGenerate) return fallback;
  // Build the structured NLU prompt listing all 7 trained districts and example places so the LLM preserves exact town/trek names.
  const prompt = `You extract trip-planning details for SmartTrip AI, whose trained destination data covers these districts and all real-life destinations, treks, base camps, villages, lakes, hills, and landmarks within their boundaries: ${TRAINED_DISTRICTS.map(({ name }) => name).join(", ")} (for example: Pokhara, Annapurna Base Camp / ABC, Machhapuchhre Base Camp, Mardi Himal, Ghandruk, Chhomrong, Jhinu Danda, Dhampus, Australian Camp, Sikles, Kapuche Lake, Khumai Danda, Pumdikot, Sarangkot, Begnas Lake, Rupa Lake in Kaski; Patan/Yala, Godawari, Phulchoki, Lakuri Bhanjyang, Bungamati, Khokana, Simba Falls in Lalitpur; Sauraha, Bharatpur, Meghauli, Madi, Upardangadhi, Jalbire Waterfall in Chitwan; Jomsom, Marpha, Kagbeni, Muktinath, Dhumba Lake, Kalopani, Lupra, Chhoser, Lo Manthang in Mustang; Ilam Bazaar, Kanyam, Shree Antu, Sandakpur, Mai Pokhari, Pashupatinagar, Panitar in Ilam; Bhaktapur, Nagarkot, Changu Narayan, Thimi, Ranikot, Sanga, Doleshwor in Bhaktapur; Thamel, Boudhanath, Swayambhunath, Pashupatinath, Kirtipur, Chandragiri, Shivapuri, Sundarijal, Sankhu, Pharping, Chobhar, Dahachok in Kathmandu).

When the user names any specific place, trek, base camp, village, or town (such as Annapurna Base Camp, Mardi Himal, Ghandruk, Pokhara, Patan, Sauraha, Jomsom, or Lo Manthang), preserve that exact place as preferences.destination. Do not replace it with its containing district: the route and transport services need the user's place name.

Merge the user's new details with existing memory. Never replace a known value with null. Do not invent missing values. Only return valid JSON with this shape:
{"preferences":{"origin":string|null,"destination":string|null,"season":string|null,"budget":{"amount":number|null,"currency":"NPR"},"duration":{"value":number|null,"unit":"days"},"travelers":number|null,"travelType":string|null,"interests":string[]},"isGeneralQuestion":boolean,"questionTopic":string|null,"userIntent":"planning"|"questioning"|"greeting"|"updating"}

USER MESSAGE: ${JSON.stringify(userInput)}
EXISTING MEMORY: ${JSON.stringify(plainObject(currentPreferences))}`;

  try {
    // Parse LLM JSON output and reconcile it with deterministic regex extractions so numbers and explicit place names stay accurate.
    const parsed = JSON.parse(await generateText(prompt, { json: true }));
    const preferences = mergePreferences(parsed.preferences, fallback.preferences);
    const budgetCountsPeople = isBudgetTravelerCountPhrase(userInput);
    if (budgetCountsPeople && !Object.hasOwn(fallback.explicitChanges, "budget")) {
      preferences.budget = plainObject(fallback.preferences.budget);
    }
    for (const [field, value] of Object.entries(fallback.explicitChanges ?? {})) {
      if (field === "destination") continue;
      if (field === "budget" || field === "duration") {
        preferences[field] = { ...plainObject(preferences[field]), ...value };
      } else {
        preferences[field] = value;
      }
    }
    // Preserve specific sub-destinations (like "Ghandruk, Kaski") when both the LLM and dictionary spot a place.
    const explicitDestination = extractSupportedDestination(userInput);
    const llmDestination = typeof parsed?.preferences?.destination === "string"
      ? parsed.preferences.destination.trim()
      : "";
    const isDistrictName = (name = "") =>
      TRAINED_DISTRICT_NAMES.some((d) => d.toLowerCase() === String(name).trim().toLowerCase());
    if (explicitDestination) {
      if (llmDestination && !isDistrictName(llmDestination) && isDistrictName(explicitDestination)) {
        preferences.destination = llmDestination.toLowerCase().includes(explicitDestination.toLowerCase())
          ? llmDestination
          : `${llmDestination}, ${explicitDestination}`;
      } else {
        preferences.destination = explicitDestination;
      }
    }
    const informationalQuestion = isInformationalTravelQuestion(userInput);
    return {
      preferences,
      isGeneralQuestion: !shouldGenerate && (informationalQuestion || parsed.isGeneralQuestion === true),
      questionTopic: typeof parsed.questionTopic === "string" ? parsed.questionTopic : null,
      userIntent: shouldGenerate ? "planning" : informationalQuestion ? "questioning" : typeof parsed.userIntent === "string" ? parsed.userIntent : "planning",
    };
  } catch {
    // Fall back cleanly to deterministic extraction if the LLM request fails or times out.
    return shouldGenerate
      ? { ...fallback, isGeneralQuestion: false, userIntent: "planning" }
      : fallback;
  }
};
