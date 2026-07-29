/**
 * AI-Agent Module: Reasoning Engine
 * Determines missing data and identifies if user asked a general question.
 */
export const reasonNextStep = (nluResult) => {
  const { preferences, isGeneralQuestion, questionTopic } = nluResult;

  // 1. Check if user is asking a question (Weather, Safety, etc.)
  if (isGeneralQuestion) {
    return { status: "ANSWER_QUESTION", topic: questionTopic, preferences };
  }

  // 2. mandatory fields for planning
  const mandatoryFields = ["destination", "budget", "duration", "travelers", "travelType", "interests"];
  const missing = [];

  if (!preferences.destination) missing.push("destination");
  if (!preferences.budget?.amount) missing.push("budget");
  if (!preferences.duration?.value) missing.push("duration");
  if (!preferences.travelers) missing.push("travelers");
  if (!preferences.travelType) missing.push("travelType");
  if (!preferences.interests || preferences.interests.length === 0) missing.push("interests");

  // 3. Final Decision
  if (missing.length === 0) {
    return { status: "READY_FOR_GENERATION", missingFields: [], preferences };
  }

  return { status: "NEED_INFO", missingFields: missing, preferences };
};

/**
 * AI-Agent Module: Response Generator
 * Generates follow-up messages based on reasoning.
 */
export const generateAiResponse = (reasoning) => {
  const { status, preferences, missingFields, topic } = reasoning;

  if (status === "ANSWER_QUESTION") {
    return `That's a great question about ${topic || 'travel'}. I'll make sure to include specific tips for that in your final plan! To continue planning, ${generateAiResponse({ ...reasoning, status: "NEED_INFO" })}`;
  }

  if (status === "READY_FOR_GENERATION") {
    return `Perfect! I've gathered all the details for your trip to ${preferences.destination}. I'm crunching the numbers and finding the best spots now... ✨`;
  }

  const field = missingFields[0];

  const questions = {
    destination: "Where are you dreaming of going? 🌏",
    budget: `Great! Approximately how much are you planning to spend for this trip to ${preferences.destination}? 💰`,
    duration: "How many days will your adventure last? 📅",
    travelers: "How many people will be joining you? 👨‍👩‍👧‍👦",
    travelType: "Is this a solo trip, or are you traveling with family, friends, or a partner? ✈️",
    interests: "What are you most interested in? (Nature, Local Food, Adventure, or Culture?) 🏔️"
  };

  return questions[field] || "Tell me more about your trip!";
};
