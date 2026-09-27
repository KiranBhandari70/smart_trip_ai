import Conversation from "../models/conversationModel.js";
import { analyzeMessage } from "./messageAnalyzer.js";
import { reasonNextStep, generateAiResponse } from "./reasoningEngine.js";
import { getCityByName } from "./DataSetServices/cityService.js";
import { getCoordinates } from "./APIServices/geocodingService.js";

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
  let aiReply = generateAiResponse(reasoning);

  // 7. If it's a general question, we could optionally use Gemini again to give a real answer
  // For now, generateAiResponse gives a "taking into account" reply.
  // Let's make it smarter:
  if (nluResult.isGeneralQuestion) {
     // We could fetch real data here (Weather, etc.) and ask Gemini to answer.
     // For this task, we'll keep the current Agent structure but acknowledge the capability.
  }

  conv.messages.push({ sender: 'ai', text: aiReply });


  await conv.save();

  return {
    status: reasoning.status,
    aiReply: aiReply,
    preferences: conv.preferences
  };
};


