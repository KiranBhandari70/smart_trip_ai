import Conversation from '../models/conversationModel.js';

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
  const prefs = {
    ...currentPrefs,
    interests: currentPrefs.interests || [],
  };

  const message = text.trim();

  // -----------------------------
  // Budget
  // -----------------------------
  const budgetMatch = message.match(/\b(\d{4,7})\b/);

  if (!prefs.budget && budgetMatch) {
    prefs.budget = Number(budgetMatch[1]);
  }

  // -----------------------------
  // Duration
  // -----------------------------
  const dayMatch = message.match(/(\d+)\s*(day|days)/i);

  if (!prefs.duration && dayMatch) {
    prefs.duration = Number(dayMatch[1]);
  }

  // -----------------------------
  // Travelers
  // -----------------------------
  const peopleMatch = message.match(/(\d+)\s*(people|persons|travellers|travelers)/i);

  if (!prefs.travelers && peopleMatch) {
    prefs.travelers = Number(peopleMatch[1]);
  }

  // -----------------------------
  // Travel Type
  // -----------------------------
  const lower = message.toLowerCase();

  if (!prefs.travelType) {
    if (lower.includes("solo")) prefs.travelType = "Solo";
    else if (lower.includes("family")) prefs.travelType = "Family";
    else if (lower.includes("couple")) prefs.travelType = "Couple";
    else if (lower.includes("friend")) prefs.travelType = "Friends";
  }

  // -----------------------------
  // Interests
  // -----------------------------
  const availableInterests = [
    "nature",
    "adventure",
    "food",
    "culture",
    "shopping",
    "nightlife",
    "beach",
    "wildlife",
    "trekking",
    "photography",
  ];

  if (prefs.interests.length === 0) {
    prefs.interests = availableInterests.filter((item) =>
      lower.includes(item)
    );
  }

  // -----------------------------
  // Destination
  // -----------------------------
  if (!prefs.destination) {

    const cleaned = message
      .replace(/\d+/g, "")
      .replace(/solo|family|friends|friend|couple/gi, "")
      .replace(/budget/gi, "")
      .replace(/day|days/gi, "")
      .replace(/travel/gi, "")
      .replace(/trip/gi, "")
      .replace(/nature|adventure|food|culture|shopping|nightlife|beach|wildlife|trekking|photography/gi, "")
      .trim();

    if (cleaned.length > 2 && cleaned.length < 40) {
      prefs.destination = cleaned;
    }
  }

  return prefs;

};

export const getOrCreateConversation = async (userId) => {
  let conversation = await Conversation.findOne({
    userId,
    status: "collecting",
  });

  if (!conversation) {
    conversation = await Conversation.create({
      userId,
      preferences: {
        destination: null,
        budget: null,
        duration: null,
        travelers: null,
        travelType: null,
        interests: [],
      },
      messages: [
        {
          sender: "ai",
          text: "Hello! 👋 I'm your Smart Trip AI. Where would you like to travel? 🌍",
        },
      ],
      status: "collecting",
    });
  }

  return conversation;
};