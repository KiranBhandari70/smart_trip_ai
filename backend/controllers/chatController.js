import * as convService from '../services/conversationService.js';
import * as tripService from '../services/tripGenerationService.js';

export const handleChatMessage = async (req, res, next) => {
  try {
    const { message } = req.body;
    const userId = req.user.id;

    // 1. Get current state
    const conversation = await convService.getOrCreateConversation(userId);

    // 2. Add user message to history
    conversation.messages.push({ sender: 'user', text: message });

    // 3. Extract info from user message
    conversation.preferences = convService.extractPreferences(message, conversation.preferences);

    // 4. Determine next step
    const nextQuestion = convService.getNextQuestion(conversation.preferences);

    if (nextQuestion) {
      // Still collecting data
      conversation.messages.push({ sender: 'ai', text: nextQuestion });
      await conversation.save();

      return res.status(200).json({
        success: true,
        type: 'chat',
        message: nextQuestion,
        preferences: conversation.preferences
      });
    } else {
      // All data collected -> Generate Trip
      conversation.status = 'generating';
      await conversation.save();

      const itinerary = await tripService.generateItinerary(conversation.preferences);

      conversation.status = 'completed';
      conversation.lastItinerary = itinerary.aiItinerary; // Save only the LLM generated JSON
      conversation.messages.push({
        sender: "ai",
        text: `Your ${conversation.preferences.duration}-day trip to ${conversation.preferences.destination} is ready! ✨`
      });
      await conversation.save();

      return res.status(200).json({
        success: true,
        type: 'itinerary',
        data: conversation.lastItinerary
      });
    }
  } catch (error) {
    next(error);
  }
};

export const getHistory = async (req, res, next) => {
    try {
        const conv = await convService.getOrCreateConversation(req.user.id);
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

    const newConv = await convService.getOrCreateConversation(userId);
    res.json({ success: true, messages: newConv.messages });
  } catch (error) {
    next(error);
  }
};

