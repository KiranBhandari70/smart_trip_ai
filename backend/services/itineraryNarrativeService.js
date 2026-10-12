import { TRAINED_DISTRICT_NAMES } from "../data/trainedDistricts.js";
import { generateAssistantText } from "./llmService.js";

const asObject = (value) => value && typeof value === "object" && !Array.isArray(value)
  ? value
  : {};

const cleanText = (value, maxLength = 420) =>
  typeof value === "string" ? value.trim().slice(0, maxLength) : "";

const tripObject = (trip) =>
  trip && typeof trip.toObject === "function" ? trip.toObject() : trip;

const relevantActivity = (activity) => ({
  id: String(activity.attractionId ?? activity.id ?? ""),
  name: activity.title ?? activity.attraction_name ?? "",
  category: activity.category ?? "",
  location: activity.location ?? "",
  sourceDescription: activity.description ?? "",
  start: activity.startTime ?? activity.start_time ?? "",
  end: activity.endTime ?? activity.end_time ?? "",
  visitHours: activity.visitDurationHours ?? activity.visit_duration_hours ?? null,
  distanceFromPreviousKm: activity.distanceFromPreviousKm ?? activity.distance_from_previous_km ?? null,
  travelHours: activity.travelTimeHours ?? activity.travel_time_hours ?? null,
});

export const buildFallbackItineraryMessage = (trip) => {
  const data = asObject(tripObject(trip));
  const days = Array.isArray(data.days) ? data.days : [];
  const lines = [`Here’s your ${data.totalDays ?? days.length}-day ${data.destination ?? "Nepal"} plan, shaped around places in SmartTrip’s trained destination data.`];

  for (const day of days) {
    const activities = Array.isArray(day.activities) ? day.activities : [];
    const items = activities.map(relevantActivity).filter((item) => item.name);
    if (!items.length) continue;
    const itineraryLine = items.map((item) => {
      const time = item.start && item.end ? ` (${item.start}–${item.end})` : item.start ? ` (${item.start})` : "";
      const description = cleanText(item.sourceDescription, 220);
      return `**${item.name}**${time}${description ? ` — ${description}` : ""}`;
    }).join(" → ");
    lines.push(`**Day ${day.day}:** ${itineraryLine}`);
  }

  const estimate = Number(data.estimatedBudget);
  if (Number.isFinite(estimate)) {
    lines.push(`The source-backed estimated trip cost is NPR ${estimate.toLocaleString("en-IN")}.`);
  }
  return lines.join("\n\n").trim() || "I’m here to help plan a Nepal trip. Tell me which district you’d like to explore.";
};

const buildNarrativePrompt = (trip) => {
  const data = asObject(tripObject(trip));
  const days = Array.isArray(data.days) ? data.days.map((day) => ({
    day: day.day,
    activities: (Array.isArray(day.activities) ? day.activities : []).map(relevantActivity),
  })) : [];
  const facts = {
    destination: data.destination,
    totalDays: data.totalDays,
    budgetCurrency: data.budgetCurrency ?? "NPR",
    estimatedBudget: data.estimatedBudget,
    days,
  };

  return `You are SmartTrip AI, a warm, concise travel-planning chat assistant. Turn the supplied schedule into a friendly opening and one short day-by-day narrative. The activities are selected by our trained recommendation and scheduling models from these districts only: ${TRAINED_DISTRICT_NAMES.join(", ")}.

Grounding rules:
- Use only the attractions, schedule times, durations, locations, descriptions, and travel distances/times in the JSON facts below.
- Do not add, rename, or recommend attractions, restaurants, hotels, fees, opening hours, or transport details.
- Do not change any itinerary facts, prices, day counts, or activity order.
- Relative descriptions may explain the supplied order or supplied distance; never claim a place is nearby unless the supplied distance supports it.
- Treat unknown costs as unknown; the estimate is not an amount actually spent.
- Return JSON only: {"intro":"short conversational welcome","days":[{"day":1,"narrative":"one or two grounded sentences"}]}. Include every supplied day exactly once, with a non-empty narrative.

FACTS: ${JSON.stringify(facts)}`;
};

export const createItineraryNarrative = async (trip, { generateText = generateAssistantText } = {}) => {
  const fallback = buildFallbackItineraryMessage(trip);
  try {
    const response = JSON.parse(await generateText(buildNarrativePrompt(trip), { json: true }));
    const sourceDays = Array.isArray(tripObject(trip)?.days) ? tripObject(trip).days : [];
    const dayRows = Array.isArray(response.days) ? response.days : [];
    if (!cleanText(response.intro, 320) || dayRows.length !== sourceDays.length) return fallback;
    const narratives = dayRows.map((row, index) => {
      if (Number(row.day) !== Number(sourceDays[index].day)) return "";
      return cleanText(row.narrative);
    });
    if (narratives.some((text) => !text)) return fallback;
    return [cleanText(response.intro, 320), ...narratives.map((text, index) => `**Day ${sourceDays[index].day}:** ${text}`)].join("\n\n");
  } catch {
    return fallback;
  }
};
