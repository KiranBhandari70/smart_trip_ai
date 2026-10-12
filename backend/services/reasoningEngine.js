/** The chat asks users for only these four trip choices; the agent supplies operational defaults. */
export const reasonNextStep = (nluResult = {}) => {
  const preferences = nluResult.preferences ?? {};
  const missingFields = [];
  if (!preferences.destination) missingFields.push("destination");
  if (!preferences.budget?.amount) missingFields.push("budget");
  if (!preferences.travelers) missingFields.push("travelers");
  if (!preferences.interests?.length) missingFields.push("interests");

  return missingFields.length
    ? { status: "NEED_INFO", missingFields, preferences }
    : { status: "READY_FOR_GENERATION", missingFields, preferences };
};

/** A warm, deterministic reply asks only for missing user choices and is never blank. */
export const generateAiResponse = (reasoning = {}) => {
  const { status, preferences = {}, missingFields = [] } = reasoning;
  if (status === "READY_FOR_GENERATION") {
    return `Lovely, I have the key details for ${preferences.destination}. I’m putting your itinerary together now. ✨`;
  }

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
