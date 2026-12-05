// This service acts as the conversation state machine (reasoning engine) for Smart Trip AI's chat assistant.
// It checks which required trip details are still missing from user preferences and builds either
// a targeted follow-up question or a confirmation message when ready to generate the itinerary.

// Inspects extracted NLU preferences and returns `{ status, missingFields, preferences }` indicating if more info is needed.
export const reasonNextStep = (nluResult = {}) => {
  const preferences = nluResult.preferences ?? {};
  // Collect any of the four mandatory itinerary fields (destination, NPR budget, travelers, interests) that are still empty.
  const missingFields = [];
  if (!preferences.destination) missingFields.push("destination");
  if (!preferences.budget?.amount) missingFields.push("budget");
  if (!preferences.travelers) missingFields.push("travelers");
  if (!preferences.interests?.length) missingFields.push("interests");

  // Return NEED_INFO when fields are missing, or READY_FOR_GENERATION once all four core preferences are known.
  return missingFields.length
    ? { status: "NEED_INFO", missingFields, preferences }
    : { status: "READY_FOR_GENERATION", missingFields, preferences };
};

// Takes the reasoning result and builds a friendly draft chat reply asking only for the missing trip details.
export const generateAiResponse = (reasoning = {}) => {
  const { status, preferences = {}, missingFields = [] } = reasoning;
  // When every required preference is filled, confirm the destination and let the user know generation is starting.
  if (status === "READY_FOR_GENERATION") {
    return `Lovely, I have the key details for ${preferences.destination}. I’m putting your itinerary together now. ✨`;
  }

  // Map each missing preference field to a clear, conversational follow-up question.
  const questions = {
    destination: "Which trained destination would you like: Kaski, Kathmandu, Chitwan, Lalitpur, Bhaktapur, Mustang, or Ilam?",
    budget: "What’s your approximate total budget in NPR?",
    travelers: "How many people are going?",
    interests: "What are you most interested in—nature, culture, adventure, food, history, or something else?",
  };
  const prompts = missingFields.map((field) => questions[field]).filter(Boolean);
  const destination = preferences.destination ? `for ${preferences.destination}` : "for your Nepal trip";
  return prompts.length
    ? `Sounds good ${destination}! To build your itinerary, ${prompts.join(" ")}`
    : "Tell me a little more about the Nepal trip you have in mind.";
};
