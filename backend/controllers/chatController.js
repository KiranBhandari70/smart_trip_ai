import { processAgentMessage, getOrCreateConversation } from '../services/conversationService.js';
import * as tripService from '../services/tripGenerationService.js';
import Conversation from '../models/conversationModel.js';

export const handleChatMessage = async (req, res, next) => {
  try {
    const { message } = req.body;
    const userId = req.user.id;

    // Use the new AI-Agent Architecture
    const result = await processAgentMessage(userId, message);

    if (result.status === "READY_FOR_GENERATION") {
      // Trigger Trip Generation
      const itineraryResponse = await tripService.generateItinerary(result.preferences);

      const itineraryData = itineraryResponse.success ? itineraryResponse.data : itineraryResponse;

      // Update conv status to completed
      await Conversation.updateOne(
        { userId, status: 'collecting' },
        { status: 'completed', lastItinerary: itineraryData }
      );

      return res.status(200).json({
        success: true,
        type: 'itinerary',
        data: itineraryData
      });
    }


    // Normal chat follow-up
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


export const getHistory = async (req, res, next) => {
    try {
        const conv = await getOrCreateConversation(req.user.id);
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



export const resetChat = async (req, res, next) => {
  try {
    const userId = req.user.id;
    // Mark old conversations as completed/cancelled
    await Conversation.updateMany({ userId, status: 'collecting' }, { status: 'completed' });

    const newConv = await getOrCreateConversation(userId);
    res.json({ success: true, messages: newConv.messages });
  } catch (error) {
    next(error);
  }
};

