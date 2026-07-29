import { processAgentMessage, getOrCreateConversation } from '../services/conversationService.js';
import * as tripService from '../services/tripGenerationService.js';
import Conversation from '../models/conversationModel.js';
import Trip from '../models/tripModel.js';

export const handleChatMessage = async (req, res, next) => {
  try {
    const { message } = req.body;
    const userId = req.user.id;
    console.log(`💬 Message from ${userId}: ${message}`);

    // Use the new AI-Agent Architecture
    const result = await processAgentMessage(userId, message);


    if (result.status === "READY_FOR_GENERATION") {
      console.log("🚀 Generating itinerary for:", result.preferences.destination);
      // Trigger Trip Generation
      const itineraryResponse = await tripService.generateItinerary(result.preferences);

      if (!itineraryResponse.success) {
        console.error("❌ Itinerary generation failed:", itineraryResponse.error);
        return res.status(500).json({ success: false, message: "AI failed to generate itinerary" });
      }

      const itineraryData = itineraryResponse.data;

      // Create a persistent Trip record automatically
      console.log("💾 Saving persistent trip to DB...");
      let newTrip;
      try {
        newTrip = await Trip.create({
          userId,
          title: itineraryData.title || `Trip to ${result.preferences.destination || 'New Destination'}`,
          destination: result.preferences.destination,
          summary: itineraryData.summary,
          estimatedBudget: result.preferences.budget?.amount,
          totalDays: result.preferences.duration?.value,
          preferences: result.preferences,
          days: Array.isArray(itineraryData.days) ? itineraryData.days : [],
          status: 'saved'
        });
      } catch (dbError) {
        console.error("❌ DB Save Error:", dbError.message);
        // Fallback: send the raw itinerary data if DB save fails
        return res.status(200).json({
          success: true,
          type: 'itinerary',
          data: { ...itineraryData, _id: null } // No ID since it failed to save
        });
      }


      // Update conv status to completed
      await Conversation.updateOne(
        { userId, status: 'collecting' },
        { status: 'completed', lastItinerary: newTrip }
      );

      console.log("✅ Trip generated and saved:", newTrip._id);
      return res.status(200).json({
        success: true,
        type: 'itinerary',
        data: newTrip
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
    console.log("♻️ Resetting chat for user:", userId);
    // Mark old conversations as completed/cancelled
    await Conversation.updateMany({ userId, status: 'collecting' }, { status: 'completed' });

    const newConv = await getOrCreateConversation(userId);
    res.json({ success: true, messages: newConv.messages });
  } catch (error) {
    next(error);
  }
};


