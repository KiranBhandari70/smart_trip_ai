import { processAgentMessage, getOrCreateConversation } from '../services/conversationService.js';
import * as tripService from '../services/tripGenerationService.js';
import Conversation from '../models/conversationModel.js';
import Trip from '../models/tripModel.js';

/**
 * Handle incoming chat messages (ChatGPT-style multiple sessions)
 */
export const handleChatMessage = async (req, res, next) => {
  try {
    const { message, conversationId } = req.body;
    const userId = req.user.id;

    // Use the AI-Agent Orchestrator
    const result = await processAgentMessage(userId, message, conversationId);

    if (result.status === "READY_FOR_GENERATION") {
      const itineraryResponse = await tripService.generateItinerary(result.preferences);

      if (!itineraryResponse.success) {
        return res.status(500).json({ success: false, message: "AI failed to generate itinerary" });
      }

      const itineraryData = itineraryResponse.data;

      // Auto-save Trip
      let newTrip;
      try {
        newTrip = await Trip.create({
          userId,
          title: itineraryData.title || `Trip to ${result.preferences.destination || 'New Destination'}`,
          destination: result.preferences.destination,
          summary: itineraryData.summary,
          estimatedBudget: result.preferences.budget?.amount,
          budgetBreakdown: itineraryData.budgetBreakdown,
          totalDays: result.preferences.duration?.value,
          preferences: result.preferences,
          days: Array.isArray(itineraryData.days) ? itineraryData.days : [],
          status: 'saved'
        });

      } catch (dbError) {
        return res.status(200).json({
          success: true,
          type: 'itinerary',
          data: { ...itineraryData, _id: null }
        });
      }

      // Mark conversation as completed but link the itinerary
      await Conversation.updateOne(
        { userId, status: 'collecting' },
        { status: 'completed', lastItinerary: newTrip }
      );

      return res.status(200).json({
        success: true,
        type: 'itinerary',
        data: newTrip
      });
    }

    // Return AI response
    return res.status(200).json({
      success: true,
      type: 'chat',
      message: result.aiReply,
      preferences: result.preferences
    });

  } catch (error) {
    next(error);
  }
};

/**
 * Fetch all past chat sessions for history list
 */
export const getAllConversations = async (req, res, next) => {
    try {
        const chats = await Conversation.find({ userId: req.user.id })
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
 * Reset/Start a completely new chat session
 */
export const resetChat = async (req, res, next) => {
  try {
    const userId = req.user.id;
    // Archive any active collections
    await Conversation.updateMany({ userId, status: 'collecting' }, { status: 'completed' });

    // Force create a brand new one
    const newConv = await Conversation.create({
      userId,
      status: 'collecting',
      title: 'New Trip Planning',
      messages: [{ sender: 'ai', text: "👋 Ready for a new adventure! Where are we going this time?" }]
    });

    res.json({ success: true, conversationId: newConv._id, messages: newConv.messages });
  } catch (error) {
    next(error);
  }
};
