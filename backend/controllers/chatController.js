// Express controller functions for the Smart Trip AI conversational travel assistant.
// Manages multi-turn chat messages, triggers Python AI itinerary generation once trip preferences are complete,
// formats friendly failure replies, and handles loading or resetting chat history in MongoDB.

import { processAgentMessage } from '../services/conversationService.js';
import { generateAndSaveTrip } from '../services/tripGenerationService.js';
import Conversation from '../models/conversationModel.js';
import { createItineraryNarrative } from '../services/itineraryNarrativeService.js';
import { TRAINED_DISTRICT_NAMES } from '../data/trainedDistricts.js';
import { BUDGET_TOO_LOW_CODE, TRIP_TOO_LONG_CODE } from '../utils/tripLimits.js';

// Helper function that appends an AI message to a user's MongoDB Conversation document and optionally saves the generated trip.
const appendAssistantReply = async (conversationId, userId, text, { trip = null, complete = false } = {}) => {
  try {
    // Find the conversation owned by this user and push the assistant's reply into the messages array.
    const conversation = await Conversation.findOne({ _id: conversationId, userId });
    if (!conversation) return;
    conversation.messages.push({ sender: 'ai', text: text || 'I’m here to help plan your Nepal trip.' });
    // Store the generated itinerary snapshot and mark the conversation completed when generation finishes.
    if (trip) conversation.lastItinerary = trip;
    if (complete) conversation.status = 'completed';
    await conversation.save();
  } catch (error) {
    console.error('Could not save the assistant conversation reply:', error.message);
  }
};

// Exact internal error text thrown when a requested place lies outside Smart Trip AI's seven trained Nepal districts.
const UNSUPPORTED_DESTINATION = "Requested destination is outside SmartTrip's seven trained districts or destination data.";

// Converts technical itinerary-generation errors into clear, polite chat replies so the user knows how to adjust their trip.
export const buildGenerationFailureMessage = (error, preferences = {}) => {
  const destination = preferences.destination || "that destination";
  // Pass through friendly messages already formatted by tripLimits for low budgets or trips longer than 30 days.
  if (error.code === BUDGET_TOO_LOW_CODE || error.code === TRIP_TOO_LONG_CODE) {
    return error.message;
  }
  // Explain which seven Nepal districts are supported if the user asked for an untrained destination.
  if (error.message === UNSUPPORTED_DESTINATION) {
    return `I can only create itineraries for places inside these trained districts: ${TRAINED_DISTRICT_NAMES.join(', ')}. Please choose a destination within one of them.`;
  }
  // Explain when fixed transport and accommodation costs in our dataset exceed the traveler's stated NPR budget.
  if (error.message === "Source-backed fixed trip costs exceed the available budget.") {
    const amount = Number(preferences.budget?.amount);
    const budget = Number.isFinite(amount) ? `NPR ${amount.toLocaleString("en-IN")}` : "the budget you gave me";
    const days = preferences.duration?.value;
    const travelers = preferences.travelers;
    const tripShape = [days ? `${days} days` : null, travelers ? `for ${travelers} travelers` : null]
      .filter(Boolean).join(" ");
    return `The source-backed fixed cost estimates for ${tripShape || destination} are above ${budget}. Please increase the budget or shorten the trip, and I’ll recalculate it.`;
  }
  // Handle missing transport routes, missing accommodations, or daily activity scheduling conflicts.
  if (error.message === "A transportation route is unavailable for the requested origin and destination.") {
    return `I couldn’t find a sourced transport route from ${preferences.origin || "your starting point"} to ${destination}. Try another starting point and I’ll check again.`;
  }
  if (error.message === "Accommodation is unavailable for the selected destination and preferences.") {
    return `I couldn’t find matching accommodation for ${destination} with those trip details. Try a different budget or trip length.`;
  }
  if (error.message === "The selected activities cannot be scheduled within the requested daily constraints.") {
    return `The available activities for ${destination} don’t fit the daily schedule constraints for this trip. Try a longer trip or different interests.`;
  }
  // Generic fallback for other 422 constraint errors or temporary Python AI service outages.
  if (error.statusCode === 422) {
    return `I couldn’t complete an itinerary for ${destination} with the available trained data and requested constraints. You can try different interests or trip details.`;
  }
  return "I have your trip details, but the itinerary service couldn’t finish this request just now. Your chat details are still here—please try again shortly.";
};

// Handles POST /api/chat: processes the user's message, extracts preferences, and either replies in chat or generates a full itinerary.
export const handleChatMessage = async (req, res, next) => {
  try {
    // Read the incoming message text, optional conversation ID, and authenticated user ID.
    const { message, conversationId } = req.body;
    const userId = req.user.id;
    if (process.env.NODE_ENV !== "production") {
      console.info(`[chat] request received; messageLength=${String(message ?? "").length}`);
    }

    // Run conversationService to update collected preferences and decide whether all required trip details are ready.
    const result = await processAgentMessage(userId, message, conversationId);
    if (process.env.NODE_ENV !== "production") {
      console.info(`[chat] agent status=${result.status}; destination=${result.preferences?.destination ?? "unset"}`);
    }

    // Once destination, duration, travelers, budget, and interests are ready, call the itinerary generator and save the trip.
    if (result.status === "READY_FOR_GENERATION") {
      const preferences = result.preferences;
      if (process.env.NODE_ENV !== "production") {
        console.info(`[chat] generating itinerary; days=${preferences.duration?.value}; travelers=${preferences.travelers}; budget=${preferences.budget?.amount}; interests=${preferences.interests?.join(",")}`);
      }
      let newTrip;
      try {
        // Build the trip payload from extracted chat preferences and save the generated Trip document in MongoDB.
        newTrip = await generateAndSaveTrip(userId, {
          origin: preferences.origin,
          destination: preferences.destination,
          number_of_days: preferences.duration?.value,
          travelers: preferences.travelers,
          budget: preferences.budget?.amount,
          interests: preferences.interests,
          season: preferences.season,
          ...(preferences.travelType ? { travel_type: preferences.travelType } : {}),
          user_latitude: preferences.lat,
          user_longitude: preferences.lon,
        });
      } catch (generationError) {
        // Convert generation errors into a helpful assistant message, store it in chat history, and return an appropriate HTTP status.
        console.error(`[chat] itinerary generation failed: ${generationError.message}`);
        const message = buildGenerationFailureMessage(generationError, preferences);
        await appendAssistantReply(result.conversationId, userId, message);
        if (generationError.code === BUDGET_TOO_LOW_CODE || generationError.code === TRIP_TOO_LONG_CODE) {
          return res.status(200).json({
            success: true,
            type: 'chat',
            message,
            preferences,
            conversationId: result.conversationId,
          });
        }
        return res.status(generationError.statusCode === 422 ? 422 : 503).json({
          success: false,
          message,
          supportedDistricts: TRAINED_DISTRICT_NAMES,
          conversationId: result.conversationId,
        });
      }

      // Generate a friendly narrative summary of the finished itinerary, save it to the conversation, and return it to the app.
      const tripJson = typeof newTrip.toObject === "function" ? newTrip.toObject() : newTrip;
      const assistantMessage = await createItineraryNarrative(tripJson);
      await appendAssistantReply(result.conversationId, userId, assistantMessage, {
        trip: tripJson,
        complete: true,
      });

      return res.status(200).json({
        success: true,
        type: 'itinerary',
        data: tripJson,
        assistantMessage,
        conversationId: result.conversationId,
      });
    }

    // If preferences are still being collected, return the AI follow-up question as a normal chat response.
    return res.status(200).json({
      success: true,
      type: 'chat',
      message: result.aiReply,
      preferences: result.preferences,
      conversationId: result.conversationId,
    });

  } catch (error) {
    next(error);
  }
};

// Handles GET /api/chat/sessions: cleans up empty sessions with no user messages and returns the user's chat list newest-first.
export const getAllConversations = async (req, res, next) => {
  try {
    const userId = req.user.id;
    // Delete placeholder conversations where the user never sent a message.
    await Conversation.deleteMany({
      userId,
      'messages.sender': { $ne: 'user' },
    });

    // Query remaining conversations for sidebar display sorted by most recently updated.
    const chats = await Conversation.find({
      userId,
      'messages.sender': 'user',
    })
      .select('title status createdAt')
      .sort('-updatedAt');

    res.json({ success: true, data: chats });
  } catch (error) {
    next(error);
  }
};

// Handles GET /api/chat/history/:id: fetches a single conversation's messages, preferences, status, and last itinerary.
export const getConversationHistory = async (req, res, next) => {
  try {
    const { id } = req.params;
    // Ensure the requested conversation exists and belongs to the authenticated user.
    const conv = await Conversation.findOne({ _id: id, userId: req.user.id });

    if (!conv) return res.status(404).json({ success: false, message: 'Chat not found' });

    res.json({
      success: true,
      messages: conv.messages,
      preferences: conv.preferences,
      status: conv.status,
      itinerary: conv.lastItinerary
    });
  } catch (error) {
    next(error);
  }
};

// Handles POST /api/chat/reset: closes any in-progress conversations for the user and returns a fresh welcome greeting.
export const resetChat = async (req, res, next) => {
  try {
    const userId = req.user.id;
    // Remove empty sessions and mark active preference-collection sessions as completed so the next message starts fresh.
    await Conversation.deleteMany({
      userId,
      'messages.sender': { $ne: 'user' },
    });
    await Conversation.updateMany(
      { userId, status: 'collecting', 'messages.sender': 'user' },
      { status: 'completed' },
    );

    res.json({
      success: true,
      conversationId: null,
      messages: [
        {
          sender: 'ai',
          text: '👋 Ready for a new adventure! Where are we going this time?',
        },
      ],
    });
  } catch (error) {
    next(error);
  }
};
