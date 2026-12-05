// This service organizes recommended attractions from the Python AI engine into balanced day-by-day schedules.
// It groups nearby stops together using GPS distance, assigns realistic morning/midday/afternoon time slots,
// adds breakfast and dinner slots, and uses the LLM to write vivid descriptions grounded in verified attraction records.

import { generateAssistantText } from "./llmService.js";

// Safely converts a value to a finite number, or returns null when it cannot be parsed.
const asNumber = (value) => {
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
};

// Standardizes an attraction object from Python AI recommendations or itinerary items into a uniform shape.
const normalizeActivity = (activity) => {
  if (!activity || typeof activity !== "object") return null;
  const id = String(activity.attraction_id ?? activity.attractionId ?? activity.id ?? "").trim();
  const title = String(activity.attraction_name ?? activity.title ?? activity.name ?? "").trim();
  if (!id || !title) return null;
  return {
    id,
    title,
    description: String(activity.description ?? "").trim(),
    category: String(activity.category ?? activity.type ?? "local experience").trim(),
    matchedInterests: Array.isArray(activity.matched_interests)
      ? activity.matched_interests.map(String)
      : Array.isArray(activity.matchedInterests) ? activity.matchedInterests.map(String) : [],
    score: asNumber(activity.recommendation_score ?? activity.final_score ?? activity.score) ?? 0,
    latitude: asNumber(activity.latitude ?? activity.coordinates?.latitude),
    longitude: asNumber(activity.longitude ?? activity.coordinates?.longitude),
    // Clamp visit duration between 45 minutes and 3 hours so each stop fits comfortably into a day.
    visitHours: Math.max(0.75, Math.min(3, asNumber(activity.visit_duration_hours ?? activity.visitDurationHours) ?? 2)),
  };
};

// Returns true if an activity's tags overlap with at least one of the user's requested travel interests.
const interestMatches = (activity, requested) => activity.matchedInterests.some(
  (interest) => requested.includes(interest.trim().toLowerCase()),
);

// Computes straight-line Haversine distance in kilometers between two GPS coordinates so nearby stops stay on the same day.
const distanceKm = (left, right) => {
  if (left.latitude === null || left.longitude === null || right.latitude === null || right.longitude === null) return Number.POSITIVE_INFINITY;
  const radians = (degrees) => degrees * Math.PI / 180;
  const dLat = radians(right.latitude - left.latitude);
  const dLon = radians(right.longitude - left.longitude);
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(radians(left.latitude)) * Math.cos(radians(right.latitude)) * Math.sin(dLon / 2) ** 2;
  return 6371 * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
};

// Formats total minutes after midnight into a 12-hour clock string such as "9:00 AM" or "3:30 PM".
const minutesToTime = (minutes) => {
  const hour24 = Math.floor(minutes / 60) % 24;
  const hour = hour24 % 12 || 12;
  return `${hour}:${String(minutes % 60).padStart(2, "0")} ${hour24 >= 12 ? "PM" : "AM"}`;
};

// Picks starting times (in minutes from midnight) depending on whether the day has 1, 2, or 3+ activities.
const activitySlots = (count) => {
  if (count >= 3) return [8 * 60 + 30, 12 * 60, 15 * 60 + 30];
  if (count === 2) return [9 * 60, 14 * 60];
  return [9 * 60];
};

// Builds a clean plain-text activity description when an LLM-generated description is unavailable.
const fallbackDescription = (activity) => {
  const source = activity.description ? ` Source information: ${activity.description}` : "";
  return `Explore ${activity.title}, a ${activity.category.toLowerCase()} stop, for about ${activity.visitHours} hours. Take time to experience the place at a comfortable pace and enjoy the surrounding area.${source}`.slice(0, 700);
};

// Assembles one day's timeline with breakfast, timed sightseeing activities, and dinner.
const dayPlan = (dayNumber, activities, descriptions) => {
  const events = [{
    startTime: "7:30 AM", endTime: "8:15 AM", title: "Breakfast",
    description: "Have breakfast at your hotel or nearby before heading out.", kind: "meal",
  }];
  const starts = activitySlots(activities.length);
  activities.forEach((activity, index) => {
    const start = starts[index];
    const end = start + Math.round(activity.visitHours * 60);
    events.push({
      startTime: minutesToTime(start), endTime: minutesToTime(end),
      title: activity.title,
      description: descriptions.get(`${dayNumber}:${activity.id}`) || fallbackDescription(activity),
      kind: "activity",
      attractionId: activity.id,
      category: activity.category,
      matchedInterests: activity.matchedInterests,
      matchesRequestedInterest: activity.matchesRequestedInterest,
      isPrimary: index === 0,
      suggestedTime: true,
    });
  });
  events.push({
    startTime: "7:00 PM", endTime: "8:00 PM", title: "Dinner",
    description: "Enjoy dinner at your hotel or choose a local restaurant near where you finish the day.", kind: "meal",
  });
  return { day: dayNumber, schedule: events };
};

// Takes the Python AI itinerary result and user payload, distributes up to 3 attractions per day, and enriches their descriptions via LLM.
export const buildDailyActivityPlan = async (aiResult, payload, { generateText = generateAssistantText } = {}) => {
  const itinerary = aiResult?.final_itinerary;
  const days = Array.isArray(itinerary?.days) ? itinerary.days : [];
  if (!days.length) return [];
  const requested = (payload.interests ?? []).map((interest) => String(interest).trim().toLowerCase());
  // Deduplicate candidate attractions across both top recommendations and scheduled day items, keeping the highest-scored record.
  const candidates = new Map();
  for (const source of [
    ...(Array.isArray(aiResult.activities?.recommendations) ? aiResult.activities.recommendations : []),
    ...days.flatMap((day) => Array.isArray(day.items) ? day.items : []),
  ]) {
    const activity = normalizeActivity(source);
    if (!activity) continue;
    const previous = candidates.get(activity.id);
    if (!previous || activity.score > previous.score || activity.description.length > previous.description.length) {
      candidates.set(activity.id, activity);
    }
  }
  // Sort the attraction pool so interest-matching and higher-scored places are prioritized first.
  const pool = [...candidates.values()]
    .map((activity) => ({ ...activity, matchesRequestedInterest: interestMatches(activity, requested) }))
    .sort((a, b) => Number(b.matchesRequestedInterest) - Number(a.matchesRequestedInterest) || b.score - a.score || a.title.localeCompare(b.title));
  const dayCount = days.length;
  const activityCount = Math.min(pool.length, dayCount * 3);
  const baseCount = Math.floor(activityCount / dayCount);
  const remainder = activityCount % dayCount;
  const targets = days.map((_, index) => baseCount + (index < remainder ? 1 : 0));
  const unused = new Map(pool.map((item) => [item.id, item]));
  const sourceByDay = days.map((day) => (Array.isArray(day.items) ? day.items : [])
      .map(normalizeActivity).filter(Boolean)
      .map((item) => unused.get(item.id))
      .filter(Boolean));
  const assigned = days.map(() => []);
  // Helper that picks the best remaining attraction for a given day, preferring original day assignments and close GPS proximity.
  const takeForDay = (dayIndex, predicate, preferSource = true) => {
    if (assigned[dayIndex].length >= targets[dayIndex]) return false;
    const sourceIds = preferSource ? new Set(sourceByDay[dayIndex].map((item) => item.id)) : null;
    const anchor = assigned[dayIndex][0];
    const options = [...unused.values()].filter(predicate).sort((a, b) => {
      const sourceOrder = sourceIds ? Number(sourceIds.has(b.id)) - Number(sourceIds.has(a.id)) : 0;
      if (sourceOrder) return sourceOrder;
      const aDistance = anchor ? distanceKm(anchor, a) : 0;
      const bDistance = anchor ? distanceKm(anchor, b) : 0;
      return aDistance - bDistance || b.score - a.score || a.title.localeCompare(b.title);
    });
    if (!options.length) return false;
    const chosen = options[0];
    assigned[dayIndex].push(chosen);
    unused.delete(chosen.id);
    return true;
  };

  // Pass 1: give every day an anchor activity matching the traveler's requested interests.
  for (let dayIndex = 0; dayIndex < assigned.length; dayIndex += 1) {
    if (targets[dayIndex] > 0) takeForDay(dayIndex, (item) => item.matchesRequestedInterest);
  }
  // Pass 2: add complementary variety stops so the day feels well-rounded.
  for (let dayIndex = 0; dayIndex < assigned.length; dayIndex += 1) {
    if (targets[dayIndex] > 1) takeForDay(dayIndex, (item) => !item.matchesRequestedInterest);
  }
  // Pass 3: fill any remaining target slots on each day using the Python scheduler's original items or nearest unused stops.
  for (let dayIndex = 0; dayIndex < assigned.length; dayIndex += 1) {
    for (const sourceItem of sourceByDay[dayIndex]) {
      if (assigned[dayIndex].length >= targets[dayIndex]) break;
      if (unused.has(sourceItem.id)) {
        assigned[dayIndex].push(sourceItem);
        unused.delete(sourceItem.id);
      }
    }
    while (assigned[dayIndex].length < targets[dayIndex] && unused.size) {
      takeForDay(dayIndex, () => true, false);
    }
  }

  // Build initial schedules with deterministic fallback descriptions first.
  const plans = assigned.map((activities, index) => dayPlan(index + 1, activities, new Map()));
  const requests = plans.map((day) => ({
    day: day.day,
    activities: day.schedule.filter((event) => event.kind === "activity").map((event) => {
      const source = candidates.get(event.attractionId);
      return {
        id: event.attractionId,
        name: event.title,
        category: event.category,
        interests: event.matchedInterests,
        visitHours: source?.visitHours,
        sourceDescription: source?.description,
      };
    }),
  }));
  // Ask the LLM to write engaging 2-3 sentence descriptions strictly grounded in the verified attraction records, falling back safely if validation fails.
  try {
    const response = JSON.parse(await generateText(
      `Create a practical, vivid, full-day activity plan using only these verified attraction records. Keep the supplied day and attraction IDs exactly as given. Do not add places, venues, prices, hours, or facts that are not in the records. For every attraction, write 2-3 concrete sentences describing what a traveler can do or notice there, grounded in its category and sourceDescription. Breakfast and dinner are handled separately; do not add lunch, hotel returns, or generic breaks. Return JSON only in this shape: {"days":[{"day":1,"activities":[{"id":"same id","description":"..."}]}]}. Source records: ${JSON.stringify(requests)}`,
      { json: true },
    ));
    if (!Array.isArray(response.days) || response.days.length !== plans.length) return plans;
    const descriptions = new Map();
    for (let index = 0; index < plans.length; index += 1) {
      const expected = requests[index].activities.map((item) => item.id);
      const row = response.days[index];
      if (Number(row.day) !== plans[index].day || !Array.isArray(row.activities) || row.activities.length !== expected.length ||
          row.activities.some((item, itemIndex) => String(item.id) !== expected[itemIndex] || typeof item.description !== "string" || item.description.trim().length < 40)) {
        return plans;
      }
      row.activities.forEach((item) => descriptions.set(`${row.day}:${item.id}`, item.description.trim().slice(0, 700)));
    }
    return assigned.map((activities, index) => dayPlan(index + 1, activities, descriptions));
  } catch {
    return plans;
  }
};
