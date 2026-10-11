/**
 * AI-Agent Module: Reasoning Engine
 * Logic to determine missing data and conversation status.
 */
export const reasonNextStep = (nluResult) => {
  const { preferences, isGeneralQuestion, questionTopic } = nluResult;

  if (isGeneralQuestion) {
    return { status: "ANSWER_QUESTION", topic: questionTopic, preferences };
  }

  // All 6 mandatory fields
  const mandatoryFields = ["origin", "destination", "season", "budget", "duration", "travelers", "travelType", "interests"];
  const missing = [];

  if (!preferences.destination) missing.push("destination");
  if (!preferences.origin) missing.push("origin");
  if (!preferences.season) missing.push("season");
  if (!preferences.budget?.amount) missing.push("budget");
  if (!preferences.duration?.value) missing.push("duration");
  if (!preferences.travelers) missing.push("travelers");
  if (!preferences.travelType) missing.push("travelType");
  if (!preferences.interests || preferences.interests.length === 0) missing.push("interests");

  if (missing.length === 0) {
    return { status: "READY_FOR_GENERATION", missingFields: [], preferences };
  }

  return { status: "NEED_INFO", missingFields: missing, preferences };
};

/**
 * AI-Agent Module: Response Generator
 * Provides follow-up questions and budget advice.
 */
export const generateAiResponse = (reasoning) => {
  const { status, preferences, missingFields, topic } = reasoning;

  if (status === "ANSWER_QUESTION") {
    return `That's a good question about ${topic || 'travel'}. I'll definitely keep that in mind. To finish your plan, ${generateAiResponse({ ...reasoning, status: "NEED_INFO" })}`;
  }

  if (status === "READY_FOR_GENERATION") {
    return `Excellent! I have all the details for your trip to ${preferences.destination}. I'm calculating the best route and activities for you now... ✨`;
  }

  const field = missingFields[0];

  // Logic to "Explain the Budget" if destination and duration are known
  if (field === "budget" && preferences.destination && preferences.duration?.value) {
    const days = preferences.duration.value;
    const travelers = preferences.travelers || 1;
    // Simple estimation logic for advice: NPR 5000/day/person as a base
    const minEstimate = days * travelers * 4000;
    const luxuryEstimate = days * travelers * 12000;

    return `For a ${days}-day trip to ${preferences.destination} for ${travelers} people, a typical budget ranges from NPR ${minEstimate.toLocaleString()} (Budget) to NPR ${luxuryEstimate.toLocaleString()} (Comfort). Approximately how much are you looking to spend? 💰`;
  }

  const questions = {
    origin: "Where will you be traveling from?",
    destination: "Where are you dreaming of going? 🌏",
    season: "Which season will you travel in?",
    duration: "How many days will your journey last? 📅",
    travelers: "How many people will be traveling in total? 👨‍👩‍👧‍👦",
    travelType: "Is this a Solo, Couple, Family, or Friends trip? ✈️",
    interests: "What are your main interests? (e.g., Adventure, Nature, Food, or Culture?) 🏔️"
  };

  return questions[field] || "Tell me more about your travel plans!";
};
