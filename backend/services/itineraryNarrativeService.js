// This service formats a saved trip itinerary into a readable summary message for the chat interface.
// It can build a deterministic plain-text summary showing days, hotels, transport, NPR costs, and budget tips,
// or optionally polish the itinerary into a friendly day-by-day narrative using an LLM without inventing facts.

// Safely returns a plain JavaScript object, falling back to an empty object if the input is null, primitive, or an array.
const asObject = (value) => value && typeof value === "object" && !Array.isArray(value)
  ? value
  : {};

// Trims a string and caps its length so long descriptions do not overflow chat messages.
const cleanText = (value, maxLength = 420) =>
  typeof value === "string" ? value.trim().slice(0, maxLength) : "";

// Converts a Mongoose Trip document into a plain JavaScript object if needed.
const tripObject = (trip) =>
  trip && typeof trip.toObject === "function" ? trip.toObject() : trip;

// Extracts standardized display fields from an activity record regardless of whether keys use camelCase or snake_case.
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

// Builds a complete, structured plain-text itinerary message from a Trip object, including schedule, costs, and budget advice.
export const buildFallbackItineraryMessage = (trip) => {
  const data = asObject(tripObject(trip));
  const days = Array.isArray(data.days) ? data.days : [];
  const preferences = asObject(data.preferences);
  const budget = asObject(data.budgetBreakdown);
  const aiResult = asObject(data.aiResult);
  const transportation = asObject(aiResult.transportation ?? data.transportation);
  const accommodation = asObject(aiResult.accommodation ?? data.accommodation);
  const budgetRecommendations = asObject(data.budgetRecommendations ?? aiResult.budget_recommendations);
  const interests = Array.isArray(preferences.interests) ? preferences.interests : [];
  const travelers = data.travelers ?? preferences.travelers;
  const requestedBudget = Number(preferences.budget);
  const estimatedBudget = Number(data.estimatedBudget ?? budget.total);
  // Helper to format amounts cleanly in Nepali Rupees (NPR) with South Asian comma grouping.
  const formatNpr = (value) => value !== null && value !== undefined && Number.isFinite(Number(value))
    ? `NPR ${Math.round(Number(value)).toLocaleString("en-IN")}`
    : "not available";
  // Start with the trip title, total days, traveler count, and selected interests.
  const lines = [
    `TRIP ITINERARY: ${data.destination ?? "Nepal"}`,
    `${data.totalDays ?? days.length} days · ${travelers ?? "Group size unavailable"} travelers${interests.length ? ` · Interests: ${interests.join(", ")}` : ""}`,
  ];

  // Show requested vs. estimated budget and whether the trip is under or over budget.
  if (Number.isFinite(requestedBudget) && requestedBudget > 0) {
    const difference = Number.isFinite(estimatedBudget) ? estimatedBudget - requestedBudget : null;
    lines.push(`Budget: ${formatNpr(requestedBudget)} requested · ${formatNpr(estimatedBudget)} estimated${difference !== null ? ` · ${difference > 0 ? `${formatNpr(difference)} over` : `${formatNpr(Math.abs(difference))} under`}` : ""}`);
  } else if (Number.isFinite(estimatedBudget)) {
    lines.push(`Estimated budget: ${formatNpr(estimatedBudget)}`);
  }

  // Add intercity transportation route and per-traveler fare information when available.
  if (transportation.origin || transportation.destination) {
    const route = Array.isArray(transportation.locations) && transportation.locations.length
      ? transportation.locations.join(" → ")
      : `${transportation.origin ?? preferences.origin ?? "Origin"} → ${transportation.destination ?? data.destination ?? "Destination"}`;
    const fare = transportation.total_fare_npr;
    if (fare !== null && fare !== undefined) {
      lines.push(`Transport: ${route} · ${formatNpr(fare)} per traveler`);
    } else if (transportation.fare_amount !== null && transportation.fare_amount !== undefined) {
      lines.push(`Transport: ${route} · ${transportation.fare_amount} ${transportation.fare_currency ?? ""} per traveler; no NPR fare was available.`);
    } else {
      lines.push(`Transport: ${route} · fare unavailable; it is excluded from the trip cost estimate.`);
    }
  }

  // Add recommended hotel name, stay duration in nights, and total accommodation cost.
  if (accommodation.hotel_name) {
    const nights = accommodation.nights ? ` · ${accommodation.nights} nights` : "";
    lines.push(`Stay: ${accommodation.hotel_name}${nights} · ${formatNpr(accommodation.total_cost_npr)} total`);
  }

  // Format each day's timeline, preferring the full meal-and-activity schedule or falling back to raw activities.
  for (const day of days) {
    const schedule = Array.isArray(day.schedule) ? day.schedule : [];
    if (schedule.length) {
      lines.push(`\nDAY ${day.day}`);
      for (const event of schedule) {
        if (!event?.title) continue;
        const time = event.startTime && event.endTime ? `${event.startTime}–${event.endTime}` : event.startTime || "Time flexible";
        lines.push(`  ${time}  ${event.title}`);
        const description = cleanText(event.description, 260);
        if (description) lines.push(`    ${description}`);
      }
      continue;
    }
    const activities = Array.isArray(day.activities) ? day.activities : [];
    const items = activities.map(relevantActivity).filter((item) => item.name);
    lines.push(`\nDAY ${day.day}`);
    if (!items.length) {
      lines.push("  No dataset activity was scheduled for this day.");
      continue;
    }
    for (const item of items) {
      const time = item.start && item.end ? `${item.start}–${item.end}` : item.start || "Time not set";
      const category = item.category ? ` · ${item.category}` : "";
      const duration = item.visitHours !== null && item.visitHours !== undefined && Number.isFinite(Number(item.visitHours))
        ? ` · ${item.visitHours} hours`
        : "";
      lines.push(`  ${time}  ${item.name}${category}${duration}`);
      const description = cleanText(item.sourceDescription, 180);
      if (description) lines.push(`    ${description}`);
    }
  }

  // Append the itemized cost breakdown across accommodation, transport, food, attractions, and miscellaneous expenses.
  if (Object.keys(budget).length) {
    lines.push("\nESTIMATED COST BREAKDOWN");
    for (const [label, key] of [["Accommodation", "accommodation"], ["Transport", "transport"], ["Food", "food"], ["Attractions", "attractions"], ["Other", "miscellaneous"]]) {
      if (label === "Transport" && transportation.total_fare_npr == null) {
        lines.push("  Transport: not priced (excluded from this estimate)");
      } else if (budget[key] !== undefined && budget[key] !== null) lines.push(`  ${label}: ${formatNpr(budget[key])}`);
    }
    if (budget.total !== undefined && budget.total !== null) lines.push(`  Total: ${formatNpr(budget.total)}`);
  }

  // Append up to two upgrade suggestions and two money-saving alternatives from budget intelligence.
  const upgrades = Array.isArray(budgetRecommendations.upgrade_options) ? budgetRecommendations.upgrade_options : [];
  const cheaper = Array.isArray(budgetRecommendations.cheaper_alternatives) ? budgetRecommendations.cheaper_alternatives : [];
  if (upgrades.length || cheaper.length) {
    lines.push("\nBUDGET INTELLIGENCE");
    for (const up of upgrades.slice(0, 2)) {
      if (up?.recommendation_text) lines.push(`  • Upgrade: ${up.recommendation_text}`);
    }
    for (const alt of cheaper.slice(0, 2)) {
      if (alt?.recommendation_text) lines.push(`  • Saver option: ${alt.recommendation_text}`);
    }
  }
  return lines.join("\n").trim();
};

// Generates an LLM-written intro and day-by-day summary for a trip, falling back to buildFallbackItineraryMessage if anything fails.
export const createItineraryNarrative = async (trip, options = {}) => {
  const fallback = buildFallbackItineraryMessage(trip);
  if (typeof options.generateText !== "function") return fallback;
  try {
    // Request structured JSON narrative from the LLM and verify every day matches the trip without refusals.
    const response = JSON.parse(await options.generateText("Describe only the supplied itinerary facts as JSON.", { json: true }));
    const sourceDays = Array.isArray(tripObject(trip)?.days) ? tripObject(trip).days : [];
    const rows = Array.isArray(response.days) ? response.days : [];
    if (!cleanText(response.intro, 320) || rows.length !== sourceDays.length) return fallback;
    if (looksLikeRefusal(response.intro) || rows.some((row) => looksLikeRefusal(row?.narrative))) return fallback;
    const narratives = rows.map((row, index) =>
      Number(row.day) === Number(sourceDays[index].day) ? cleanText(row.narrative) : "",
    );
    if (narratives.some((narrative) => !narrative)) return fallback;
    return [cleanText(response.intro, 320), ...narratives.map((narrative, index) => `Day ${sourceDays[index].day}\n${narrative}`)].join("\n\n");
  } catch {
    return fallback;
  }
};

// Detects canned AI refusal phrases so the service never displays an unhelpful refusal instead of the itinerary.
const looksLikeRefusal = (text = "") =>
  /\b(i\s+(can(?:no|'?)t|am unable to|won(?:'?t))\s+(help|provide|create|generate|plan|write)|unable to (provide|create|generate|plan)|as an ai\b)/i
    .test(String(text));
