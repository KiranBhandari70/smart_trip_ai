import { generateAssistantText } from "./llmService.js";
import { extractSupportedDestination, TRAINED_DISTRICTS } from "../data/trainedDistricts.js";

const plainObject = (value) => {
  if (value && typeof value.toObject === "function") return value.toObject();
  return value && typeof value === "object" && !Array.isArray(value) ? value : {};
};

const keepExistingWhenMissing = (next, previous) =>
  next === undefined || next === null || next === "" ? previous : next;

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

const parseBudget = (message) => {
  const match = message.match(/(?:npr|rs\.?|rupees?)\s*([\d,]+(?:\.\d+)?)\s*(k)?\b|\b([\d,]+(?:\.\d+)?)(\s*k)\b/i);
  if (!match) return null;
  const amount = Number((match[1] ?? match[3]).replaceAll(",", ""));
  return Number.isFinite(amount) ? amount * ((match[2] ?? match[4]) ? 1000 : 1) : null;
};

const parseDuration = (message) => {
  const text = message.toLowerCase();
  const week = text.match(/\b(?:(\d+)\s+weeks?|a\s+week|one\s+week|1\s+week)\b/i);
  if (week) return { value: Number(week[1] ?? 1) * 7, unit: "days" };
  const days = text.match(/\b(\d{1,2})\s+days?\b/i);
  return days ? { value: Number(days[1]), unit: "days" } : null;
};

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
  const travelers = text.match(/\b(\d{1,2})\s+(?:people|persons|travelers|travellers|adults|friends|of\s+(?:us|them))\b/i);
  if (travelers) changes.travelers = Number(travelers[1]);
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
  return {
    preferences: merged,
    explicitChanges: changes,
    isGeneralQuestion: ( /\b(what|which|how|why|can|could|where|when|is|are)\b/i.test(text) && text.includes("?") ) ||
      /\b(tell me|show me|list|recommend|suggest|give me)\b.*\b(destinations?|attractions?|districts?|places?|things to do)\b/i.test(text),
    questionTopic: null,
    userIntent: Object.keys(changes).length && !(
      ( /\b(what|which|how|why|can|could|where|when|is|are)\b/i.test(text) && text.includes("?") ) ||
      /\b(tell me|show me|list|recommend|suggest|give me)\b.*\b(destinations?|attractions?|districts?|places?|things to do)\b/i.test(text)
    ) ? "planning" : "questioning",
  };
};

export const analyzeMessage = async (userInput, currentPreferences = {}, { generateText = generateAssistantText } = {}) => {
  const fallback = deterministicExtraction(userInput, currentPreferences);
  const prompt = `You extract trip-planning details for SmartTrip AI, whose trained destination data covers only: ${TRAINED_DISTRICTS.map(({ name }) => name).join(", ")} (Pokhara is in Kaski; Patan/Yala are in Lalitpur; Sauraha is in Chitwan; Jomsom and Lo Manthang are in Mustang).

When the user names a specific supported place such as Pokhara, Patan, Sauraha, Jomsom, or Lo Manthang, preserve that exact place as preferences.destination. Do not replace it with its containing district: the route and transport services need the user's place name. Use the district list only to constrain which trained recommendations may be returned.

Merge the user's new details with existing memory. Never replace a known value with null. Do not invent missing values. Only return valid JSON with this shape:
{"preferences":{"origin":string|null,"destination":string|null,"season":string|null,"budget":{"amount":number|null,"currency":"NPR"},"duration":{"value":number|null,"unit":"days"},"travelers":number|null,"travelType":string|null,"interests":string[]},"isGeneralQuestion":boolean,"questionTopic":string|null,"userIntent":"planning"|"questioning"|"greeting"|"updating"}

USER MESSAGE: ${JSON.stringify(userInput)}
EXISTING MEMORY: ${JSON.stringify(plainObject(currentPreferences))}`;

  try {
    const parsed = JSON.parse(await generateText(prompt, { json: true }));
    const preferences = mergePreferences(parsed.preferences, fallback.preferences);
    // Exact values parsed from the user's words win over an LLM normalization.
    // This prevents e.g. "50K" becoming NPR 50 or "a week" becoming a default.
    for (const [field, value] of Object.entries(fallback.explicitChanges ?? {})) {
      if (field === "budget" || field === "duration") {
        preferences[field] = { ...plainObject(preferences[field]), ...value };
      } else {
        preferences[field] = value;
      }
    }
    // Keep an explicitly named supported city/alias for route and transport lookup,
    // even when the LLM normalizes it to the containing trained district.
    const explicitDestination = extractSupportedDestination(userInput);
    if (explicitDestination) preferences.destination = explicitDestination;
    return {
      preferences,
      isGeneralQuestion: parsed.isGeneralQuestion === true,
      questionTopic: typeof parsed.questionTopic === "string" ? parsed.questionTopic : null,
      userIntent: typeof parsed.userIntent === "string" ? parsed.userIntent : "planning",
    };
  } catch {
    return fallback;
  }
};
