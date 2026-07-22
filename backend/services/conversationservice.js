import Conversation from '../models/conversationmodel.js';

/**
 * Determines the next question based on missing preferences
 */
export const getNextQuestion = (preferences) => {
  if (!preferences.destination) return "Where would you like to travel? 🌏";
  if (!preferences.budget) return `Great! What is your approximate budget for the trip to ${preferences.destination}? 💰`;
  if (!preferences.duration) return "How many days are you planning to stay? 📅";
  if (!preferences.travelers) return "How many people are traveling? 👨‍👩‍👧‍👦";
  if (!preferences.travelType) return "Is this a Solo, Family, Couple, or Friends trip? ✈️";
  if (!preferences.interests || preferences.interests.length === 0) {
    return "What are your main interests? (e.g., Nature, Food, Adventure, Culture) 🏔️";
  }
  return null; // All info collected
};

/**
 * Simulates AI info extraction from user text.
 * Later, this will call an LLM (OpenAI/Gemini) to parse the message.
 */
export const extractPreferences = (text, currentPrefs) => {
  const updatedPrefs = { ...currentPrefs };
  const lowerText = text.toLowerCase();

  // Simple heuristic parsing (Temporary placeholder for LLM)
  if (!updatedPrefs.destination && text.length > 2) updatedPrefs.destination = text;
  else if (!updatedPrefs.budget && /\d+/.test(text)) updatedPrefs.budget = parseInt(text.match(/\d+/)[0]);
  else if (!updatedPrefs.duration && /\d+/.test(text)) updatedPrefs.duration = parseInt(text.match(/\d+/)[0]);
  else if (!updatedPrefs.travelers && /\d+/.test(text)) updatedPrefs.travelers = parseInt(text.match(/\d+/)[0]);
  else if (!updatedPrefs.travelType) updatedPrefs.travelType = text;
  else if (updatedPrefs.interests.length === 0) updatedPrefs.interests = text.split(',').map(i => i.trim());

  return updatedPrefs;
};

export const getOrCreateConversation = async (userId) => {
  let conv = await Conversation.findOne({ userId, status: 'collecting' });
  if (!conv) {
    conv = await Conversation.create({
      userId,
      messages: [{ sender: 'ai', text: "Hello! 👋 I'm your Smart Trip AI. Let's plan your perfect journey. Where would you like to travel?" }]
    });
  }
  return conv;
};
