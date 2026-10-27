import { generateAssistantText } from "./llmService.js";

const asNumber = (value) => {
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
};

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
    visitHours: Math.max(0.75, Math.min(3, asNumber(activity.visit_duration_hours ?? activity.visitDurationHours) ?? 2)),
  };
};

const interestMatches = (activity, requested) => activity.matchedInterests.some(
  (interest) => requested.includes(interest.trim().toLowerCase()),
);

const distanceKm = (left, right) => {
  if (left.latitude === null || left.longitude === null || right.latitude === null || right.longitude === null) return Number.POSITIVE_INFINITY;
  const radians = (degrees) => degrees * Math.PI / 180;
  const dLat = radians(right.latitude - left.latitude);
  const dLon = radians(right.longitude - left.longitude);
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(radians(left.latitude)) * Math.cos(radians(right.latitude)) * Math.sin(dLon / 2) ** 2;
  return 6371 * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
};

const minutesToTime = (minutes) => {
  const hour24 = Math.floor(minutes / 60) % 24;
  const hour = hour24 % 12 || 12;
  return `${hour}:${String(minutes % 60).padStart(2, "0")} ${hour24 >= 12 ? "PM" : "AM"}`;
};

const activitySlots = (count) => {
  if (count >= 3) return [8 * 60 + 30, 12 * 60, 15 * 60 + 30];
  if (count === 2) return [9 * 60, 14 * 60];
  return [9 * 60];
};

const fallbackDescription = (activity) => {
  const source = activity.description ? ` Source information: ${activity.description}` : "";
  return `Explore ${activity.title}, a ${activity.category.toLowerCase()} stop, for about ${activity.visitHours} hours. Take time to experience the place at a comfortable pace and enjoy the surrounding area.${source}`.slice(0, 700);
};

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

/** Balance the source-backed recommendations across days, then ask the configured LLM to describe each real stop. */
export const buildDailyActivityPlan = async (aiResult, payload, { generateText = generateAssistantText } = {}) => {
  const itinerary = aiResult?.final_itinerary;
  const days = Array.isArray(itinerary?.days) ? itinerary.days : [];
  if (!days.length) return [];
  const requested = (payload.interests ?? []).map((interest) => String(interest).trim().toLowerCase());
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

  // Spread interest matches across days first so the requested theme is present in each day's lead activity.
  for (let dayIndex = 0; dayIndex < assigned.length; dayIndex += 1) {
    if (targets[dayIndex] > 0) takeForDay(dayIndex, (item) => item.matchesRequestedInterest);
  }
  // Pair each lead with a different, non-matching suggestion whenever the catalog has one.
  for (let dayIndex = 0; dayIndex < assigned.length; dayIndex += 1) {
    if (targets[dayIndex] > 1) takeForDay(dayIndex, (item) => !item.matchesRequestedInterest);
  }
  // If there are too few matching (or non-matching) records, fill the remaining slots from verified suggestions.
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
