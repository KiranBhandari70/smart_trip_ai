import { analyzeMessage } from "./messageAnalyzer.js";
import { reasonNextStep, generateAiResponse } from "./reasoningEngine.js";
import { getCoordinates } from "./APIServices/geocodingService.js";
import { config } from "../config/env.js";
import { validateDestination } from "./pythonAiClient.js";
import { TRAINED_DISTRICT_NAMES } from "../data/trainedDistricts.js";
import Conversation from "../models/conversationModel.js";

const seasonForDate = (date) => {
  const month = date.getMonth() + 1;
  if (month >= 3 && month <= 5) return "spring";
  if (month >= 6 && month <= 8) return "monsoon";
  if (month >= 9 && month <= 11) return "autumn";
  return "winter";
};

export const applyAgentDefaults = (preferences = {}, { now = new Date() } = {}) => {
  const configuredDays = Number.isInteger(config.defaultTripDays) && config.defaultTripDays >= 1 && config.defaultTripDays <= 30
    ? config.defaultTripDays
    : 3;
  return {
    ...preferences,
    origin: preferences.origin || config.defaultTripOrigin || "Kathmandu",
    season: preferences.season || seasonForDate(now),
    duration: preferences.duration?.value
      ? preferences.duration
      : { value: configuredDays, unit: "days" },
  };
};

/**
 * Orchestrates the AI-Agent Conversation Flow
 */
export const getOrCreateConversation = async (userId, conversationId = null) => {
  let conversation;

  if (conversationId) {
    conversation = await Conversation.findOne({ _id: conversationId, userId });
  } else {
    conversation = await Conversation.findOne({
      userId,
      status: "collecting",
    });
  }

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

/**
 * Main AI Agent Logic
 */
export const processAgentMessage = async (userId, userMessage, conversationId = null) => {
  // 1. Memory Manager: Load state
  const conv = await getOrCreateConversation(userId, conversationId);

  // 2. Message Analyzer: NLU parsing with Gemini
  const nluResult = await analyzeMessage(userMessage, conv.preferences);
  nluResult.preferences = applyAgentDefaults(nluResult.preferences);

  // Confirm scope against the Python recommendation catalog. The ranker owns
  // destination-to-district mapping; Node keeps no duplicate destination list.
  if (nluResult.preferences.destination &&
      nluResult.preferences.destination !== conv.preferences.destination) {
    try {
      await validateDestination(nluResult.preferences.destination);
    } catch (error) {
      if (error.statusCode === 422 && error.message.startsWith("Requested destination is outside")) {
        const aiReply = `Sorry, I can only build itineraries for destinations inside these trained districts: ${TRAINED_DISTRICT_NAMES.join(", ")}. Please choose a place within one of them.`;
        nluResult.preferences.destination = conv.preferences.destination || null;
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
      // If Python is temporarily unavailable, preserve the conversation and
      // let the normal generation path return its controlled service error.
    }
  }

  // 3. Data Validation & Enrichment
  if (nluResult.preferences.destination && nluResult.preferences.destination !== conv.preferences.destination) {
    const coords = await getCoordinates(nluResult.preferences.destination);
    if (coords) {
      // Store real-world coordinates and normalized name in memory
      nluResult.preferences.lat = coords.latitude;
      nluResult.preferences.lon = coords.longitude;
      // Optionally update name to the official one from geocoding
      nluResult.preferences.destination = coords.name;

      // Update Chat Title
      conv.title = `Trip to ${coords.name}`;
    }
  }

  // 4. Update Memory
  conv.preferences = nluResult.preferences;

  conv.messages.push({ sender: 'user', text: userMessage });

  // 5. Reasoning Engine: Evaluate state
  const reasoning = reasonNextStep(nluResult);

  // 6. Response Generator: Contextual follow-up
  const draftReply = generateAiResponse(reasoning);
  const aiReply = draftReply;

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


