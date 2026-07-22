/**
 * Interfaces with the Python AI Service to generate a structured itinerary
 */
export const generateItinerary = async (preferences) => {
    // In production, this calls the Python service:
    // const response = await axios.post(process.env.PYTHON_AI_URL, preferences);

    // Mocking a structured JSON response for now
    return {
        title: `Adventure in ${preferences.destination}`,
        summary: `A personalized ${preferences.duration}-day trip focused on ${preferences.interests.join(', ')}.`,
        estimatedBudget: preferences.budget,
        totalDays: preferences.duration,
        days: [
            {
                day: 1,
                activities: [
                    {
                        title: "Arrival & City Exploration",
                        description: "Check-in and visit the local landmark.",
                        location: preferences.destination,
                        startTime: "10:00 AM",
                        duration: "4 hours",
                        estimatedCost: 0
                    }
                ]
            }
        ]
    };
};
