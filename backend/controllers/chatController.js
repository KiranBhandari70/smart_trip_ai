import { processAgentMessage } from '../services/conversationService.js';
import { generateAndSaveTrip } from '../services/tripGenerationService.js';
import Conversation from '../models/conversationModel.js';
import { createItineraryNarrative } from '../services/itineraryNarrativeService.js';
import { TRAINED_DISTRICT_NAMES } from '../data/trainedDistricts.js';
import { BUDGET_TOO_LOW_CODE, TRIP_TOO_LONG_CODE } from '../utils/tripLimits.js';

const appendAssistantReply = async (conversationId, userId, text, { trip = null, complete = false } = {}) => {
  try {
    const conversation = await Conversation.findOne({ _id: conversationId, userId });
    if (!conversation) return;
    conversation.messages.push({ sender: 'ai', text: text || 'I’m here to help plan your Nepal trip.' });
    if (trip) conversation.lastItinerary = trip;
    if (complete) conversation.status = 'completed';
    await conversation.save();
  } catch (error) {
    console.error('Could not save the assistant conversation reply:', error.message);
  }
};

const UNSUPPORTED_DESTINATION = "Requested destination is outside SmartTrip's seven trained districts or destination data.";

export const buildGenerationFailureMessage = (error, preferences = {}) => {
  const destination = preferences.destination || "that destination";
  if (error.code === BUDGET_TOO_LOW_CODE || error.code === TRIP_TOO_LONG_CODE) {
    return error.message;
  }
  if (error.message === UNSUPPORTED_DESTINATION) {
    return `I can only create itineraries for places inside these trained districts: ${TRAINED_DISTRICT_NAMES.join(', ')}. Please choose a destination within one of them.`;
  }
  if (error.message === "Source-backed fixed trip costs exceed the available budget.") {
    const amount = Number(preferences.budget?.amount);
    const budget = Number.isFinite(amount) ? `NPR ${amount.toLocaleString("en-IN")}` : "the budget you gave me";
    const days = preferences.duration?.value;
    const travelers = preferences.travelers;
    const tripShape = [days ? `${days} days` : null, travelers ? `for ${travelers} travelers` : null]
      .filter(Boolean).join(" ");
    return `The source-backed fixed cost estimates for ${tripShape || destination} are above ${budget}. Please increase the budget or shorten the trip, and I’ll recalculate it.`;
  }
  if (error.message === "A transportation route is unavailable for the requested origin and destination.") {
    return `I couldn’t find a sourced transport route from ${preferences.origin || "your starting point"} to ${destination}. Try another starting point and I’ll check again.`;
  }
  if (error.message === "Accommodation is unavailable for the selected destination and preferences.") {
    return `I couldn’t find matching accommodation for ${destination} with those trip details. Try a different budget or trip length.`;
  }
  if (error.message === "The selected activities cannot be scheduled within the requested daily constraints.") {
    return `The available activities for ${destination} don’t fit the daily schedule constraints for this trip. Try a longer trip or different interests.`;
  }
  if (error.statusCode === 422) {
    return `I couldn’t complete an itinerary for ${destination} with the available trained data and requested constraints. You can try different interests or trip details.`;
  }
  return "I have your trip details, but the itinerary service couldn’t finish this request just now. Your chat details are still here—please try again shortly.";
};

/**
 * Handle incoming chat messages (ChatGPT-style multiple sessions)
 */
export const handleChatMessage = async (req, res, next) => {
  try {
    const { message, conversationId } = req.body;
    const userId = req.user.id;
    if (process.env.NODE_ENV !== "production") {
      console.info(`[chat] request received; messageLength=${String(message ?? "").length}`);
    }

    const result = await processAgentMessage(userId, message, conversationId);
    if (process.env.NODE_ENV !== "production") {
      console.info(`[chat] agent status=${result.status}; destination=${result.preferences?.destination ?? "unset"}`);
    }

    if (result.status === "READY_FOR_GENERATION") {
      const preferences = result.preferences;
      if (process.env.NODE_ENV !== "production") {
        console.info(`[chat] generating itinerary; days=${preferences.duration?.value}; travelers=${preferences.travelers}; budget=${preferences.budget?.amount}; interests=${preferences.interests?.join(",")}`);
      }
      let newTrip;
      try {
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
        console.error(`[chat] itinerary generation failed: ${generationError.message}`);
        const message = buildGenerationFailureMessage(generationError, preferences);
        await appendAssistantReply(result.conversationId, userId, message);
        if (generationError.code === BUDGET_TOO_LOW_CODE || generationError.code === TRIP_TOO_LONG_CODE) {
          // Friendly guidance, not a failure: show it as a normal chat reply.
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

/**
 * Fetch all past chat sessions for history list (only sessions with traveler + AI messages)
 */
export const getAllConversations = async (req, res, next) => {
  try {
    const userId = req.user.id;
    // Remove any legacy empty sessions that have no traveler messages
    await Conversation.deleteMany({
      userId,
      'messages.sender': { $ne: 'user' },
    });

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

/**
 * Fetch a specific conversation's full message history
 */
export const getConversationHistory = async (req, res, next) => {
  try {
    const { id } = req.params;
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

/**
 * Reset/Start a completely new chat session without saving an empty chat to DB
 */
export const resetChat = async (req, res, next) => {
  try {
    const userId = req.user.id;
    // Delete any unstarted collecting sessions that have no traveler message
    await Conversation.deleteMany({
      userId,
      'messages.sender': { $ne: 'user' },
    });
    // Mark any active sessions that DO have traveler messages as completed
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
