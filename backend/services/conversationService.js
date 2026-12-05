// This service manages the multi-turn AI chat conversation for planning trips in Smart Trip AI.
// It extracts trip preferences from each user message, answers general catalog questions, validates
// that destinations are inside supported Nepal districts, checks trip/budget limits, and decides when to generate an itinerary.

import { analyzeMessage, hasCompleteTripPreferences } from "./messageAnalyzer.js";
import { reasonNextStep, generateAiResponse } from "./reasoningEngine.js";
import { getCoordinates } from "./APIServices/geocodingService.js";
import { config } from "../config/env.js";
import { validateDestination } from "./pythonAiClient.js";
import { getStoredOrFreshTravelCatalog } from "./travelCatalogService.js";
import { TRAINED_DISTRICT_NAMES } from "../data/trainedDistricts.js";
import { generateAssistantText, looksLikeRefusal } from "./llmService.js";
import { buildCatalogFallbackAnswer } from "./catalogAnswerService.js";
import Conversation from "../models/conversationModel.js";
import {
  MAX_TRIP_DAYS,
  buildBudgetTooLowMessage,
  buildTripTooLongMessage,
  isBudgetTooLow,
  isTripTooLong,
} from "../utils/tripLimits.js";

// Maps a calendar date to one of Nepal's four travel seasons (spring, monsoon, autumn, or winter).
const seasonForDate = (date) => {
  const month = date.getMonth() + 1;
  if (month >= 3 && month <= 5) return "spring";
  if (month >= 6 && month <= 8) return "monsoon";
  if (month >= 9 && month <= 11) return "autumn";
  return "winter";
};

// Converts numbers or shorthand strings like "30k" or "25,000" into a finite JavaScript number, or null if invalid.
const asFiniteNumber = (value) => {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value !== "string") return null;
  const trimmed = value.trim();
  const multiplier = /k$/i.test(trimmed) ? 1000 : 1;
  const parsed = Number(trimmed.replaceAll(",", "").replace(/k$/i, "").trim());
  return Number.isFinite(parsed) ? parsed * multiplier : null;
};

// Parses a value as a rounded integer and returns it only if it falls within [minimum, maximum].
const asBoundedInt = (value, minimum, maximum) => {
  const parsed = asFiniteNumber(value);
  if (parsed === null) return null;
  const rounded = Math.round(parsed);
  return rounded >= minimum && rounded <= maximum ? rounded : null;
};

// Normalizes raw trip preference fields (travelers, duration, NPR budget, and coordinates) into clean numeric values.
export const coerceTripPreferences = (preferences = {}) => {
  const next = { ...preferences };
  const travelers = asBoundedInt(next.travelers, 1, 20);
  if (travelers !== null) next.travelers = travelers;
  const days = asBoundedInt(next.duration?.value, 1, MAX_TRIP_DAYS);
  if (days !== null) next.duration = { ...next.duration, value: days, unit: "days" };
  const budgetAmount = asFiniteNumber(next.budget?.amount);
  if (budgetAmount !== null && budgetAmount > 0) {
    next.budget = { ...next.budget, amount: budgetAmount, currency: "NPR" };
  }
  const lat = asFiniteNumber(next.lat);
  const lon = asFiniteNumber(next.lon);
  if (lat !== null) next.lat = lat;
  if (lon !== null) next.lon = lon;
  return next;
};

// Fills in default origin (Kathmandu), current season, and default trip duration when the user has not specified them.
export const applyAgentDefaults = (preferences = {}, { now = new Date() } = {}) => {
  const configuredDays = Number.isInteger(config.defaultTripDays) && config.defaultTripDays >= 1 && config.defaultTripDays <= MAX_TRIP_DAYS
    ? config.defaultTripDays
    : 3;
  const coerced = coerceTripPreferences(preferences);
  return {
    ...coerced,
    origin: coerced.origin || config.defaultTripOrigin || "Kathmandu",
    season: coerced.season || seasonForDate(now),
    duration: coerced.duration?.value
      ? coerced.duration
      : { value: configuredDays, unit: "days" },
  };
};

// Loads an existing conversation for the user by ID (or active "collecting" session), or creates a new chat with a greeting.
export const getOrCreateConversation = async (userId, conversationId = null) => {
  let conversation;

  // Look up the requested conversation ID, or find the user's open trip-planning conversation.
  if (conversationId) {
    conversation = await Conversation.findOne({ _id: conversationId, userId });
  } else {
    conversation = await Conversation.findOne({
      userId,
      status: "collecting",
    });
  }

  // Start a brand-new conversation document with a friendly welcome message if none exists.
  if (!conversation) {
    conversation = await Conversation.create({
      userId,
      status: "collecting",
      title: "New Trip Planning",
      messages: [
        {
          sender: "ai",
          text: "👋 Hi! I'm Smart Trip AI. Tell me about the trip you're planning. I'll ask only if I need more information.",
        },
      ],
    });
  }
  return conversation;
};

// Processes a single user chat message, updates conversation memory, validates preferences, and returns the AI's reply and status.
export const processAgentMessage = async (userId, userMessage, conversationId = null) => {
  const conv = await getOrCreateConversation(userId, conversationId);

  // Extract updated trip preferences and user intent from the new chat message.
  const nluResult = await analyzeMessage(userMessage, conv.preferences);
  const previousAssistantMessage = [...(conv.messages ?? [])]
    .reverse()
    .find((message) => message.sender === "ai")?.text ?? "";
  const previousGenerationFailed = /couldn.t complete an itinerary|available activities .*daily schedule constraints|itinerary service couldn.t finish/i
    .test(previousAssistantMessage);
  const asksWhyGenerationFailed = isGenerationFailureQuestion(userMessage);
  const shortRetryFollowup = /^(?:so|okay|ok|yes|try again|please try|can you try|could you try|retry)[.!?,\s]*$/i
    .test(String(userMessage).trim());
  const priorPreferences = conv.preferences?.toObject?.() ?? conv.preferences ?? {};
  // If the previous itinerary attempt failed and the user asks what went wrong, explain clearly without losing saved preferences.
  if (previousGenerationFailed && asksWhyGenerationFailed) {
    const destination = priorPreferences.destination || nluResult.preferences.destination || "your destination";
    const aiReply = `I found activities for ${destination}, but the itinerary scheduler rejected the plan because they did not fit its daily time slots. Your trip details are still saved. I should retry with a more flexible schedule instead of sending you a list of attractions.`;
    conv.preferences = nluResult.preferences;
    conv.messages.push({ sender: "user", text: userMessage });
    conv.messages.push({ sender: "ai", text: aiReply });
    await conv.save();
    return {
      status: "ANSWERED_QUESTION",
      aiReply,
      preferences: conv.preferences,
      conversationId: conv._id,
    };
  }
  // Treat short retry confirmations like "ok try again" as a planning intent when full preferences are already saved.
  if (previousGenerationFailed && shortRetryFollowup &&
      priorPreferences.destination && Number(priorPreferences.budget?.amount) > 0 &&
      Number(priorPreferences.travelers) > 0 && priorPreferences.interests?.length) {
    nluResult.isGeneralQuestion = false;
    nluResult.userIntent = "planning";
  }
  nluResult.preferences = applyAgentDefaults(nluResult.preferences);

  // Answer general Nepal travel questions from the synced catalog when the user is asking for info rather than generating a trip.
  const shouldGenerateItinerary = hasCompleteTripPreferences(nluResult.preferences) &&
    nluResult.userIntent === "planning";
  if ((nluResult.isGeneralQuestion || nluResult.userIntent === "questioning") && !shouldGenerateItinerary) {
    conv.preferences = nluResult.preferences;
    conv.messages.push({ sender: "user", text: userMessage });
    let aiReply = "I couldn't load the trained Nepal travel catalog right now. Please try again shortly.";
    try {
      const catalog = await getStoredOrFreshTravelCatalog();
      aiReply = buildCatalogFallbackAnswer(userMessage, catalog, conv.preferences);
    } catch (error) {
      console.error("Could not read the trained travel catalog:", error.message);
    }
    conv.messages.push({ sender: "ai", text: aiReply });
    await conv.save();
    return {
      status: "ANSWERED_QUESTION",
      aiReply,
      preferences: conv.preferences,
      conversationId: conv._id,
    };
  }

  // Validate the chosen destination with the Python AI service (using geocoding fallback if needed) to ensure it is in the 7 trained districts.
  const destinationChanged =
    nluResult.preferences.destination &&
    nluResult.preferences.destination !== conv.preferences.destination;
  if (nluResult.preferences.destination) {
    if (destinationChanged) {
      nluResult.preferences.lat = null;
      nluResult.preferences.lon = null;
    }
    try {
      let validation;
      try {
        validation = await validateDestination(nluResult.preferences.destination);
      } catch (firstError) {
        if (firstError.statusCode === 422) {
          const geocoded = await getCoordinates(nluResult.preferences.destination);
          if (geocoded && Number.isFinite(geocoded.latitude) && Number.isFinite(geocoded.longitude)) {
            validation = await validateDestination(nluResult.preferences.destination, geocoded);
          } else {
            throw firstError;
          }
        } else {
          throw firstError;
        }
      }
      if (Number.isFinite(validation?.latitude) && Number.isFinite(validation?.longitude)) {
        nluResult.preferences.lat = validation.latitude;
        nluResult.preferences.lon = validation.longitude;
      }
    } catch (error) {
      // Politely inform the user and revert destination if they asked for a place outside our trained Nepal districts.
      if (error.statusCode === 422 && error.message.startsWith("Requested destination is outside")) {
        const aiReply = `Sorry, I can only build itineraries for destinations inside these trained districts: ${TRAINED_DISTRICT_NAMES.join(", ")}. Please choose a place within one of them.`;
        nluResult.preferences.destination = destinationChanged ? (conv.preferences.destination || null) : null;
        conv.preferences = nluResult.preferences;
        conv.messages.push({ sender: "user", text: userMessage });
        conv.messages.push({ sender: "ai", text: aiReply });
        await conv.save();
        return {
          status: "OUT_OF_SCOPE",
          aiReply,
          preferences: conv.preferences,
          conversationId: conv._id,
        };
      }
    }
  }

  // Ensure coordinates and conversation title are updated whenever a valid destination is present.
  if (nluResult.preferences.destination) {
    const requestedDestination = nluResult.preferences.destination;
    if (!Number.isFinite(nluResult.preferences.lat) || !Number.isFinite(nluResult.preferences.lon)) {
      const coords = await getCoordinates(requestedDestination);
      if (coords) {
        nluResult.preferences.lat = coords.latitude;
        nluResult.preferences.lon = coords.longitude;
      }
    }
    nluResult.preferences.destination = requestedDestination;
    conv.title = `Trip to ${requestedDestination}`;
  }

  // Enforce maximum trip length and minimum realistic NPR budget before proceeding to generation.
  const limitReply = checkTripLimits(nluResult.preferences);
  if (limitReply) {
    conv.preferences = limitReply.preferences;
    conv.messages.push({ sender: "user", text: userMessage });
    conv.messages.push({ sender: "ai", text: limitReply.aiReply });
    await conv.save();
    return {
      status: limitReply.status,
      aiReply: limitReply.aiReply,
      preferences: conv.preferences,
      conversationId: conv._id,
    };
  }

  // Save the updated preferences and user message, then decide whether we still need missing fields or are ready to generate.
  conv.preferences = nluResult.preferences;

  conv.messages.push({ sender: 'user', text: userMessage });

  const reasoning = reasonNextStep(nluResult);

  // Polish the follow-up question with the LLM so the chat feels natural while keeping the base template as a safe fallback.
  const draftReply = generateAiResponse(reasoning);
  let aiReply = draftReply;
  if (reasoning.status !== "READY_FOR_GENERATION") {
    try {
      const polished = await generateAssistantText(
        `You are SmartTrip AI. Rewrite this follow-up as a short, warm chat message. Ask only for the missing details already listed. Do not invent places, prices, or itineraries. Allowed destinations are only: ${TRAINED_DISTRICT_NAMES.join(", ")} and places inside those districts. Never say you cannot help plan a trip.\n\nBASE REPLY: ${draftReply}`,
      );
      if (polished && !looksLikeRefusal(polished)) aiReply = polished;
    } catch {
      aiReply = draftReply;
    }
  }

  if (reasoning.status !== "READY_FOR_GENERATION") {
    conv.messages.push({ sender: 'ai', text: aiReply || "Tell me which of the seven supported districts you’d like to explore." });
  }
  await conv.save();

  return {
    status: reasoning.status,
    aiReply: aiReply || "Tell me a little more about the Nepal trip you have in mind.",
    preferences: conv.preferences,
    conversationId: conv._id,
  };
};

// Checks if the requested trip duration is too long or the NPR budget is unrealistically low, returning an error reply if so.
export const checkTripLimits = (preferences = {}) => {
  const days = asFiniteNumber(preferences.duration?.value);
  if (isTripTooLong(days)) {
    return {
      status: "TRIP_TOO_LONG",
      aiReply: buildTripTooLongMessage(days),
      preferences: { ...preferences, duration: { value: null, unit: "days" } },
    };
  }
  const budget = asFiniteNumber(preferences.budget?.amount);
  const travelers = asFiniteNumber(preferences.travelers) || 1;
  if (budget !== null && budget > 0 && isBudgetTooLow(budget, days || 1, travelers)) {
    return {
      status: "BUDGET_TOO_LOW",
      aiReply: buildBudgetTooLowMessage(budget, days || 1, travelers),
      preferences: { ...preferences, budget: { amount: null, currency: "NPR" } },
    };
  }
  return null;
};

// Detects when the user is asking why a previous itinerary generation failed (for example, "what went wrong?").
export const isGenerationFailureQuestion = (message = "") =>
  /\bwhy\s+(?:can(?:not|['’]t)|could(?:not|n['’]t)|did(?:not|n['’]t))\s+you\b|\bwhat\s+(?:went wrong|happened)\b|\bwhy\s+(?:did|does)\s+(?:the\s+)?(?:itinerary|trip|plan)\s+(?:fail|not work)\b/i
    .test(String(message).trim());

