// This service orchestrates the end-to-end trip generation pipeline in Smart Trip AI.
// It validates user trip inputs and budget/day limits, resolves GPS coordinates, calls the Python AI
// recommendation engine, plans daily schedules, enriches real dataset pricing, and saves the Trip in MongoDB.

import Trip from "../models/tripModel.js";
import { getCoordinates } from "./APIServices/geocodingService.js";
import { requestItinerary } from "./pythonAiClient.js";
import { buildDailyActivityPlan } from "./dailyActivityPlanner.js";
import { enrichTripWithAiModels } from "./itineraryEnrichmentService.js";
import {
  MAX_TRIP_DAYS,
  budgetTooLowError,
  isBudgetTooLow,
  isTripTooLong,
  tripTooLongError,
} from "../utils/tripLimits.js";

// Supported Nepal bus/highway fare classes recognized by the Department of Transport Management (DoTM) dataset.
const ALLOWED_FARE_TYPES = new Set([
  "old",
  "normal",
  "deluxe",
  "super_deluxe",
]);

// Throws an Error carrying an HTTP statusCode so Express controllers can return a clean error response.
const fail = (message, statusCode = 400) => {
  const error = new Error(message);
  error.statusCode = statusCode;
  throw error;
};

// Parses a number or comma-formatted string as a rounded integer within [minimum, maximum], or returns null.
const asPositiveInt = (value, minimum, maximum) => {
  const parsed = typeof value === "number" ? value : Number(String(value ?? "").replaceAll(",", ""));
  if (!Number.isFinite(parsed)) return null;
  const rounded = Math.round(parsed);
  return rounded >= minimum && rounded <= maximum ? rounded : null;
};

// Parses a positive NPR amount, supporting comma separators and "k" shorthand (e.g., "30k" -> 30000).
const asPositiveNumber = (value) => {
  const parsed = typeof value === "number" ? value : Number(String(value ?? "").replaceAll(",", "").replace(/k$/i, ""));
  if (!Number.isFinite(parsed) || parsed <= 0) return null;
  return /k$/i.test(String(value).trim()) ? parsed * 1000 : parsed;
};

// Validates and normalizes an incoming trip generation request body, enforcing day caps, traveler bounds, and minimum NPR budget.
export const validateTripRequest = (body = {}) => {
  // Verify required string fields for origin, destination (defaulting blank destination to "suggest"), and season.
  if (typeof body.origin !== "string" || !body.origin.trim()) {
    fail("origin is required.");
  }
  if (body.destination === undefined || body.destination === null || String(body.destination).trim() === "") {
    body.destination = "suggest";
  } else if (typeof body.destination !== "string") {
    fail("destination is required.");
  }
  if (typeof body.season !== "string" || !body.season.trim()) {
    fail("season is required.");
  }
  // Check trip length limits, group size (1-20 travelers), and realistic minimum NPR budget.
  const requestedDays = Number(String(body.number_of_days ?? "").replaceAll(",", ""));
  if (isTripTooLong(requestedDays)) {
    throw tripTooLongError(requestedDays);
  }
  const numberOfDays = asPositiveInt(body.number_of_days, 1, MAX_TRIP_DAYS);
  if (numberOfDays === null) {
    fail(`number_of_days must be an integer from 1 to ${MAX_TRIP_DAYS}.`);
  }
  const travelers = asPositiveInt(body.travelers, 1, 20);
  if (travelers === null) {
    fail("travelers must be an integer from 1 to 20.");
  }
  const budget = asPositiveNumber(body.budget);
  if (budget === null) {
    fail("budget must be a positive number in NPR.");
  }
  if (isBudgetTooLow(budget, numberOfDays, travelers)) {
    throw budgetTooLowError(budget, numberOfDays, travelers);
  }
  body.number_of_days = numberOfDays;
  body.travelers = travelers;
  body.budget = budget;
  // Validate interests array, optional transport fare class, travel type alias, and paired GPS coordinate fields.
  if (!Array.isArray(body.interests) || body.interests.length === 0 ||
      body.interests.some((interest) => typeof interest !== "string" || !interest.trim())) {
    fail("interests must be a non-empty array of strings.");
  }
  if (body.fare_type !== undefined && !ALLOWED_FARE_TYPES.has(body.fare_type)) {
    fail("fare_type is unsupported.");
  }
  if (body.travelType !== undefined && body.travel_type === undefined) {
    body.travel_type = body.travelType;
  }
  if (body.travel_type !== undefined && (typeof body.travel_type !== "string" || !body.travel_type.trim())) {
    delete body.travel_type;
  }
  const hasLatitude = body.user_latitude !== undefined;
  const hasLongitude = body.user_longitude !== undefined;
  if (hasLatitude !== hasLongitude) {
    fail("user_latitude and user_longitude must be supplied together.");
  }
  if (hasLatitude && (!Number.isFinite(body.user_latitude) || !Number.isFinite(body.user_longitude))) {
    fail("Destination coordinates must be finite numbers.");
  }
  const hasOriginLatitude = body.origin_latitude !== undefined;
  const hasOriginLongitude = body.origin_longitude !== undefined;
  if (hasOriginLatitude !== hasOriginLongitude) {
    fail("origin_latitude and origin_longitude must be supplied together.");
  }
  if (hasOriginLatitude && (!Number.isFinite(body.origin_latitude) || !Number.isFinite(body.origin_longitude))) {
    fail("Origin coordinates must be finite numbers.");
  }
  return body;
};

// Copies optional configuration fields from source onto target only when they are defined.
const pickOptional = (source, target, fields) => {
  for (const field of fields) {
    if (source[field] !== undefined) target[field] = source[field];
  }
};

// Validates the request, geocodes the destination if coordinates were not supplied, and builds the clean Python AI payload.
export const buildAiRequest = async (body, coordinateResolver = getCoordinates) => {
  validateTripRequest(body);
  let latitude = body.user_latitude;
  let longitude = body.user_longitude;
  const resolvedDestination = body.destination.trim();
  const isAutoDestination = ["suggest", "auto", "any", "recommended"].includes(resolvedDestination.toLowerCase());
  // Geocode named destinations automatically so the Python engine has accurate latitude and longitude.
  if (latitude === undefined && !isAutoDestination) {
    const coordinates = await coordinateResolver(body.destination);
    if (coordinates && Number.isFinite(coordinates.latitude) && Number.isFinite(coordinates.longitude)) {
      latitude = coordinates.latitude;
      longitude = coordinates.longitude;
    }
  }

  const payload = {
    origin: body.origin.trim(),
    destination: resolvedDestination,
    interests: body.interests.map((interest) => interest.trim()),
    season: body.season.trim(),
    number_of_days: body.number_of_days,
    travelers: body.travelers,
    budget: body.budget,
    ...(Number.isFinite(latitude) && Number.isFinite(longitude)
      ? { user_latitude: latitude, user_longitude: longitude }
      : {}),
    fare_type: body.fare_type ?? "normal",
    ...(body.origin_latitude !== undefined
      ? { origin_latitude: body.origin_latitude, origin_longitude: body.origin_longitude }
      : {}),
  };
  pickOptional(body, payload, [
    "rooms",
    "hotel_max_price_per_night",
    "max_distance_km",
    "preferred_duration_hours",
    "top_k",
    "travel_type",
  ]);
  return payload;
};

// Ensures a section of the Python AI response is a non-null plain object, throwing HTTP 502 if malformed.
const requireObject = (value, label) => {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    fail(`AI service returned an invalid ${label}.`, 502);
  }
  return value;
};

// Transforms the raw Python AI itinerary and budget response into a validated Trip document ready for MongoDB storage.
export const mapAiResultToTrip = (aiResult, payload, userId) => {
  // Verify top-level itinerary and budget sections exist and have valid totals and day counts.
  requireObject(aiResult, "response");
  const itinerary = requireObject(aiResult.final_itinerary, "itinerary");
  const budget = requireObject(aiResult.budget_optimization, "budget result");
  const baseline = requireObject(budget.baseline_budget, "baseline budget");
  const allocation = requireObject(budget.optimized_budget, "budget allocation");
  const sourceMetadata = budget.price_sources || {};
  const unpricedIds = new Set((sourceMetadata.unpriced_attraction_ids || []).map(String));
  const recommendations = aiResult.activities?.recommendations || [];
  const recommendationById = new Map(recommendations.map((item) => [
    String(item.attraction_id ?? item.id), item,
  ]));
  if (!Number.isFinite(baseline.total) || !Number.isFinite(allocation.total) ||
      baseline.total < 0 || allocation.total < 0) {
    fail("AI service returned an invalid budget summary.", 502);
  }
  if (!Array.isArray(itinerary.days) || itinerary.days.length !== payload.number_of_days ||
      itinerary.duration_days !== payload.number_of_days) {
    fail("AI service returned an invalid number of itinerary days.", 502);
  }

  // Map each day's scheduled items and merge any LLM-planned daily schedule events with attraction metadata and fees.
  const requestedInterests = (payload.interests || []).map((value) => String(value).trim().toLowerCase());
  const days = itinerary.days.map((day, dayIndex) => {
    if (!Array.isArray(day.items)) fail("AI service returned malformed itinerary activities.", 502);
    const activities = day.items.map((item) => {
      if (!item || item.attraction_id === undefined || !item.attraction_name ||
          !item.start_time || !item.end_time || !Number.isFinite(item.latitude) ||
          !Number.isFinite(item.longitude)) {
        fail("AI service returned a malformed activity.", 502);
      }
      const recommendation = recommendationById.get(String(item.attraction_id)) || {};
      let estimatedCost = item.estimated_cost_npr;
      if (!Number.isFinite(estimatedCost)) {
        for (const key of [
          "estimated_cost_npr", "average_cost_npr", "cost_npr",
          "entry_fee_npr", "entry_fee", "estimated_cost", "cost",
        ]) {
          if (Number.isFinite(recommendation[key]) && recommendation[key] >= 0) {
            estimatedCost = recommendation[key];
            break;
          }
        }
      }
      const isUnpriced = unpricedIds.has(String(item.attraction_id)) ||
        sourceMetadata.attraction_fee_status === "unknown";
      const activity = {
        startTime: item.start_time,
        endTime: item.end_time,
        title: item.attraction_name,
        description: item.description,
        location: item.location || item.attraction_name,
        travelInfo: item.travel_info,
        attractionId: item.attraction_id,
        category: item.category,
        coordinates: {
          latitude: item.latitude,
          longitude: item.longitude,
        },
        recommendationScore: item.score,
        visitDurationHours: item.visit_duration_hours,
        distanceFromPreviousKm: item.distance_from_previous_km,
        travelTimeHours: item.travel_time_hours,
        matchedInterests: Array.isArray(item.matched_interests) ? item.matched_interests.map(String) : [],
        matchesRequestedInterest: Array.isArray(item.matched_interests) && item.matched_interests.some(
          (interest) => requestedInterests.includes(String(interest).trim().toLowerCase()),
        ),
        attractionFeeStatus: isUnpriced || !Number.isFinite(estimatedCost) ? "unknown" : "priced",
      };
      if (Number.isFinite(estimatedCost)) activity.estimatedCost = estimatedCost;
      return activity;
    });
    const schedule = aiResult.daily_schedule?.[dayIndex]?.schedule || buildDaySchedule(day.items, requestedInterests);
    const existingById = new Map(activities.map((activity) => [String(activity.attractionId), activity]));
    const scheduledActivities = schedule
      .filter((item) => item.kind === "activity" && item.attractionId != null)
      .map((event) => {
        const id = String(event.attractionId);
        const existing = existingById.get(id);
        const recommendation = recommendationById.get(id) || {};
        if (existing) {
          return {
            ...existing,
            startTime: event.startTime,
            endTime: event.endTime,
            title: event.title,
            description: event.description || existing.description,
            category: event.category || existing.category,
            matchedInterests: Array.isArray(event.matchedInterests) ? event.matchedInterests : existing.matchedInterests,
            matchesRequestedInterest: event.matchesRequestedInterest === true,
          };
        }
        const matchedInterests = Array.isArray(event.matchedInterests)
          ? event.matchedInterests.map(String)
          : Array.isArray(recommendation.matched_interests) ? recommendation.matched_interests.map(String) : [];
        const estimatedCost = ["estimated_cost_npr", "average_cost_npr", "cost_npr", "entry_fee_npr", "entry_fee", "estimated_cost", "cost"]
          .map((key) => recommendation[key])
          .find((value) => Number.isFinite(value) && value >= 0);
        const isUnpriced = unpricedIds.has(id) || sourceMetadata.attraction_fee_status === "unknown" || !Number.isFinite(estimatedCost);
        return {
          startTime: event.startTime,
          endTime: event.endTime,
          title: event.title,
          description: event.description,
          location: recommendation.location || event.title,
          attractionId: event.attractionId,
          category: event.category || recommendation.category,
          coordinates: {
            latitude: recommendation.latitude ?? recommendation.coordinates?.latitude,
            longitude: recommendation.longitude ?? recommendation.coordinates?.longitude,
          },
          recommendationScore: recommendation.recommendation_score ?? recommendation.score,
          visitDurationHours: recommendation.visit_duration_hours,
          distanceFromPreviousKm: recommendation.distance_from_previous_km,
          travelTimeHours: recommendation.travel_time_hours,
          matchedInterests,
          matchesRequestedInterest: event.matchesRequestedInterest === true,
          attractionFeeStatus: isUnpriced ? "unknown" : "priced",
          ...(Number.isFinite(estimatedCost) ? { estimatedCost } : {}),
        };
      });
    return {
      day: day.day,
      activities: scheduledActivities.length ? scheduledActivities : activities,
      schedule,
    };
  });

  // Guard against duplicate attraction IDs appearing across multiple days.
  const ids = days.flatMap((day) => day.activities.map((activity) => String(activity.attractionId)));
  if (new Set(ids).size !== ids.length) fail("AI service returned duplicate attractions.", 502);

  // Build summary notes explaining budget differences, fallback schedules, or approximate transport fares.
  const destination = itinerary.destination || payload.destination;
  const attractionCount = days.reduce((sum, day) => sum + day.activities.length, 0);
  const fallbackUsed = aiResult.activities?.activity_fallback?.used === true;
  const requestedBudget = Number(payload.budget);
  const budgetNote = Number.isFinite(requestedBudget) && baseline.total > requestedBudget
    ? ` Estimated cost is NPR ${Math.round(baseline.total).toLocaleString("en-US")}, slightly above the requested budget.`
    : "";
  const activityNote = fallbackUsed
    ? " Some activities use nearby interests or a more flexible schedule."
    : "";
  const transportEstimated = itinerary.transportation?.estimated === true;
  const transportUnavailable = itinerary.transportation?.fare_available === false ||
    (itinerary.transportation && itinerary.transportation.total_fare_npr == null);
  const transportNote = transportUnavailable
    ? " Transport could not be priced and is excluded from this estimate."
    : transportEstimated
      ? " Transportation is an approximate fare estimate; verify before travel."
      : "";

  const localFoods = Array.isArray(aiResult.local_foods)
    ? aiResult.local_foods
    : Array.isArray(itinerary.local_foods)
      ? itinerary.local_foods
      : [];
  const budgetRecommendations =
    aiResult.budget_recommendations ||
    budget.budget_recommendations ||
    itinerary.budget_recommendations ||
    null;
  const travelType = payload.travel_type || itinerary.travel_type;

  // Assemble the complete Trip document including days, budget breakdown, local foods, hotel, and transportation.
  const tripDoc = {
    userId,
    title: `Trip to ${destination}`,
    destination,
    summary: `${itinerary.duration_days} day itinerary with ${attractionCount} scheduled attractions.${activityNote}${budgetNote}${transportNote}`,
    estimatedBudget: baseline.total,
    budgetCurrency: "NPR",
    budgetBreakdown: baseline,
    budgetAllocation: budget.optimized_budget,
    totalDays: itinerary.duration_days,
    preferences: { ...payload, destination },
    days,
    aiResult,
    status: "saved",
  };
  if (travelType) tripDoc.travelType = travelType;
  if (localFoods.length) tripDoc.restaurants = localFoods;
  if (budgetRecommendations) tripDoc.budgetRecommendations = budgetRecommendations;
  const hotelObj = aiResult.accommodation || itinerary.accommodation;
  if (hotelObj && typeof hotelObj === "object") tripDoc.accommodation = hotelObj;
  const transportObj = aiResult.transportation || itinerary.transportation;
  if (transportObj && typeof transportObj === "object") tripDoc.transportation = transportObj;
  return tripDoc;
};

// Converts a 12-hour clock string (e.g., "9:30 AM") into minutes after midnight for chronological sorting.
const timeToMinutes = (value) => {
  const match = String(value || "").match(/^(\d{1,2}):(\d{2})\s*(AM|PM)$/i);
  if (!match) return null;
  let hour = Number(match[1]) % 12;
  if (match[3].toUpperCase() === "PM") hour += 12;
  return hour * 60 + Number(match[2]);
};

// Builds a default daily timeline wrapping raw Python itinerary items between 7:30 AM breakfast and 7:00 PM dinner.
const buildDaySchedule = (items, requestedInterests) => {
  const schedule = [{ startTime: "7:30 AM", endTime: "8:15 AM", title: "Breakfast", description: "Have breakfast at your hotel or nearby before heading out.", kind: "meal" }];
  for (const item of items) {
    const matchesRequestedInterest = Array.isArray(item.matched_interests) && item.matched_interests.some(
      (interest) => requestedInterests.includes(String(interest).trim().toLowerCase()),
    );
    schedule.push({ startTime: item.start_time, endTime: item.end_time, title: item.attraction_name, description: item.description || `Explore ${item.attraction_name} as a ${item.category || "local experience"} stop.`, kind: "activity", matchesRequestedInterest, suggestedTime: true });
  }
  schedule.push({ startTime: "7:00 PM", endTime: "8:00 PM", title: "Dinner", description: "Enjoy dinner at your hotel or choose a local restaurant near where you finish the day.", kind: "meal" });
  return schedule.sort((a, b) => (timeToMinutes(a.startTime) ?? 0) - (timeToMinutes(b.startTime) ?? 0));
};

// Factory that wires together request building, Python AI generation, daily scheduling, pricing enrichment, and MongoDB saving.
export const createTripGenerationService = ({
  tripModel = Trip,
  aiRequest = requestItinerary,
  coordinateResolver = getCoordinates,
  schedulePlanner = buildDailyActivityPlan,
  enrichmentService = enrichTripWithAiModels,
} = {}) => ({
  // Runs the full generation pipeline for a user and persists the resulting Trip document in MongoDB.
  async generateAndSave(userId, body) {
    const payload = await buildAiRequest(body, coordinateResolver);
    const aiResult = await aiRequest(payload);
    aiResult.daily_schedule = await schedulePlanner(aiResult, payload);
    const tripDocument = mapAiResultToTrip(aiResult, payload, userId);
    await enrichmentService(tripDocument, payload);
    tripDocument.title = tripDocument.destination
      ? `Trip to ${tripDocument.destination}`
      : "Your Trip Itinerary";
    return tripModel.create(tripDocument);
  },
});

// Default singleton service instance used by Express route controllers.
const defaultService = createTripGenerationService();

// Public helper that generates, enriches, and saves a complete trip itinerary for the given user.
export const generateAndSaveTrip = (userId, body) =>
  defaultService.generateAndSave(userId, body);
