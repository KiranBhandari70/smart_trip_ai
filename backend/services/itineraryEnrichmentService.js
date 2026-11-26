import { extractValidJsonString, generateAssistantResult } from "./llmService.js";

const parseJsonObject = (text) => {
  if (!text) return null;
  if (typeof text === "object" && !Array.isArray(text)) return text;
  const extracted = extractValidJsonString(String(text));
  if (extracted) {
    try {
      const parsed = JSON.parse(extracted);
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) return parsed;
    } catch {
      // Fall through to permissive cleanup below.
    }
  }
  const cleaned = String(text)
    .trim()
    .replace(/<think>[\s\S]*?<\/think>/gi, "")
    .replace(/^```(?:json)?/i, "")
    .replace(/```$/i, "")
    .trim();
  try {
    const parsed = JSON.parse(cleaned);
    return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : null;
  } catch {
    const match = cleaned.match(/\{[\s\S]*\}/);
    if (!match) return null;
    try {
      const parsed = JSON.parse(match[0]);
      return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : null;
    } catch {
      return null;
    }
  }
};

const normalizeKey = (value = "") =>
  String(value)
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();

const normalizePlace = (value = "") =>
  String(value)
    .toLowerCase()
    .replace(/,\s*nepal$/i, "")
    .replace(/[^a-z0-9]+/g, " ")
    .trim();

/** Parse numeric NPR values from numbers or formatted strings like "NPR 3,500" or "Free". */
const parseNprNumber = (value) => {
  if (value === null || value === undefined || typeof value === "boolean") return null;
  if (typeof value === "number") return Number.isFinite(value) ? value : null;
  const text = String(value).trim();
  if (!text) return null;
  if (/^(?:free|no fee|included|none)$/i.test(text)) return 0;
  const cleaned = text
    .replace(/,/g, "")
    .replace(/\b(?:npr|rs\.?|rupees?)\b/gi, "")
    .trim();
  const rangeMatch = cleaned.match(/^(\d+(?:\.\d+)?)\s*[-–to]+\s*(\d+(?:\.\d+)?)$/i);
  if (rangeMatch) {
    const low = Number(rangeMatch[1]);
    const high = Number(rangeMatch[2]);
    if (Number.isFinite(low) && Number.isFinite(high)) return (low + high) / 2;
  }
  const numMatch = cleaned.match(/-?\d+(?:\.\d+)?/);
  if (!numMatch) return null;
  const parsed = Number(numMatch[0]);
  return Number.isFinite(parsed) ? parsed : null;
};

/**
 * Sanitize and clamp a parsed NPR amount to [min, max].
 * When min > 0, non-positive (<= 0) values fall back; when min === 0, 0 is valid.
 */
const sanitizePrice = (value, min, max, fallback) => {
  const parsed = parseNprNumber(value);
  if (parsed === null) return Math.round(fallback);
  if (min > 0 ? parsed <= 0 : parsed < 0) return Math.round(fallback);
  return Math.round(Math.min(max, Math.max(min, parsed)));
};

const estimateCategoryCostNpr = (title = "", category = "") => {
  const text = `${title} ${category}`.toLowerCase();
  if (/national park|safari|wildlife|conservation|breeding|zoo|rafting|zipline|paragliding|cable car/.test(text)) {
    return 500;
  }
  if (/boating|kayak|canoe|lake|cruise|cultural show|dance/.test(text)) {
    return 350;
  }
  if (/durbar|unesco|palace|museum|fort|dzong/.test(text)) {
    return 250;
  }
  if (/cave|gorge|waterfall|falls|botanical|garden|wetland/.test(text)) {
    return 150;
  }
  if (/viewpoint|sunrise|sunset|hill|tower|danda|sarangkot|nagarkot|pagoda/.test(text)) {
    return 100;
  }
  if (/temple|stupa|monastery|gompa|shrine|pilgrimage|chorten|heritage/.test(text)) {
    return 100;
  }
  return 150;
};

const fallbackHotelPricePerNight = (destination = "", travelType = "") => {
  const typeText = String(travelType || "").toLowerCase();
  const destText = String(destination || "").toLowerCase();
  if (/luxury|premium|resort/.test(typeText)) return 7500;
  if (/budget|backpack|student/.test(typeText)) return 1800;
  if (/mustang|jomsom|muktinath|lo manthang/.test(destText)) return 2600;
  if (/pokhara|kaski|kathmandu|chitwan|sauraha|lalitpur|bhaktapur/.test(destText)) return 3000;
  return 2500;
};

const fallbackFoodPerPersonPerDay = (destination = "", travelType = "") => {
  const typeText = String(travelType || "").toLowerCase();
  const destText = String(destination || "").toLowerCase();
  if (/luxury|premium/.test(typeText)) return 2200;
  if (/mustang|jomsom|lo manthang/.test(destText)) return 1500;
  if (/ilam|kanyam|sandakpur/.test(destText) || /budget|backpack|student/.test(typeText)) return 900;
  return 1100;
};

const fallbackLocalTransportPerDay = (destination = "") => {
  const destText = String(destination || "").toLowerCase();
  if (/mustang|jomsom|lo manthang|muktinath/.test(destText)) return 500;
  return 300;
};

const fallbackDishCosts = (food = {}) => {
  const text = `${food.name || food.food_name || ""} ${food.experience_type || ""} ${food.meal_type || ""} ${food.food_type || ""}`.toLowerCase();
  if (/street food|snack|tea|chiya|coffee|bakery|dessert|beverage|corn|samosa|lassi|bara/.test(text)) {
    return { min: 100, avg: 200, max: 300 };
  }
  if (/thakali|thali|set meal|fine dining|dinner|restaurant|feast|bhoj/.test(text)) {
    return { min: 350, avg: 500, max: 700 };
  }
  return { min: 200, avg: 350, max: 500 };
};

const estimateFallbackTransportFare = (origin = "", destination = "", fareType = "normal", isSamePlace = false) => {
  if (isSamePlace) {
    return {
      fareNpr: 150,
      distanceKm: 10,
      transportType: "local_transit",
    };
  }
  const pair = `${origin} ${destination}`.toLowerCase();
  let baseFare = 850;
  let distanceKm = 180;
  let transportType = "tourist_bus";

  if (/mustang|jomsom|muktinath|lo manthang/.test(pair)) {
    baseFare = 2400;
    distanceKm = 365;
    transportType = "deluxe_bus_jeep";
  } else if (/ilam|kanyam|sandakpur|antu/.test(pair)) {
    baseFare = 2100;
    distanceKm = 580;
    transportType = "long_route_bus";
  } else if (/pokhara|kaski|sarangkot|begnas/.test(pair) && /kathmandu|lalitpur|bhaktapur/.test(pair)) {
    baseFare = 1100;
    distanceKm = 200;
    transportType = "tourist_bus";
  } else if (/chitwan|sauraha|bharatpur|meghauli/.test(pair)) {
    baseFare = 800;
    distanceKm = 155;
    transportType = "tourist_bus";
  } else if (
    /kathmandu|lalitpur|patan|bhaktapur|nagarkot|kirtipur/.test(origin.toLowerCase()) &&
    /kathmandu|lalitpur|patan|bhaktapur|nagarkot|kirtipur/.test(destination.toLowerCase())
  ) {
    baseFare = 200;
    distanceKm = 16;
    transportType = "local_valley_transit";
  }

  const multiplier =
    fareType === "super_deluxe" ? 1.45 : fareType === "deluxe" ? 1.2 : fareType === "old" ? 0.9 : 1.0;
  return {
    fareNpr: Math.round(baseFare * multiplier),
    distanceKm,
    transportType,
  };
};

const buildFallbackActivitiesForDestination = (destination, existingTitles, baseCoords) => {
  const dest = String(destination || "Nepal").trim();
  const templates = [
    {
      title: `${dest} Heritage & Cultural Walk`,
      category: "Culture & Heritage",
      description: `Guided walk through the historic temples, courtyards, and local artisan lanes of ${dest}.`,
      estimatedCost: 200,
      matchedInterests: ["culture", "heritage"],
    },
    {
      title: `${dest} Scenic Viewpoint & Nature Trail`,
      category: "Nature & Viewpoint",
      description: `Enjoy panoramic valley and Himalayan vistas along a scenic walking trail in ${dest}.`,
      estimatedCost: 150,
      matchedInterests: ["nature", "scenic"],
    },
    {
      title: `${dest} Traditional Market & Craft Exploration`,
      category: "Local Experience",
      description: `Explore local markets, handicrafts, and traditional tea stalls in the heart of ${dest}.`,
      estimatedCost: 250,
      matchedInterests: ["culture", "food"],
    },
    {
      title: `${dest} Sunset Cultural & Photography Spot`,
      category: "Sightseeing",
      description: `Relax at a popular local viewpoint in ${dest} for golden-hour photography and evening ambiance.`,
      estimatedCost: 150,
      matchedInterests: ["scenic", "nature"],
    },
    {
      title: `${dest} Community Village & Shrine Visit`,
      category: "Heritage & Spiritual",
      description: `Visit a peaceful local shrine and surrounding traditional neighborhood near ${dest}.`,
      estimatedCost: 100,
      matchedInterests: ["heritage", "culture"],
    },
  ];
  return templates
    .filter((item) => !existingTitles.has(item.title.toLowerCase()))
    .map((item, idx) => ({
      ...item,
      coordinates: {
        latitude: Number((baseCoords.latitude + (idx - 2) * 0.004).toFixed(5)),
        longitude: Number((baseCoords.longitude + (idx - 2) * 0.004).toFixed(5)),
      },
    }));
};

const rebuildDayScheduleFromActivities = (activities = []) => {
  const slots = [
    { startTime: "9:00 AM", endTime: "10:30 AM" },
    { startTime: "11:00 AM", endTime: "12:30 PM" },
    { startTime: "2:00 PM", endTime: "3:30 PM" },
    { startTime: "4:00 PM", endTime: "5:30 PM" },
    { startTime: "5:45 PM", endTime: "6:45 PM" },
  ];

  const normalizedActivities = activities.map((act, idx) => {
    const slot = slots[idx] || { startTime: act.startTime || "2:00 PM", endTime: act.endTime || "3:30 PM" };
    return {
      ...act,
      startTime: act.startTime || slot.startTime,
      endTime: act.endTime || slot.endTime,
    };
  });

  const schedule = [
    {
      startTime: "7:30 AM",
      endTime: "8:15 AM",
      title: "Breakfast",
      description: "Have breakfast at your hotel or a nearby local cafe before starting the day.",
      kind: "meal",
    },
  ];

  normalizedActivities.forEach((act, idx) => {
    if (idx === 2) {
      schedule.push({
        startTime: "12:30 PM",
        endTime: "1:30 PM",
        title: "Lunch & Midday Break",
        description: "Enjoy an authentic Nepali lunch near your midday stop.",
        kind: "meal",
      });
    }
    const event = {
      startTime: act.startTime,
      endTime: act.endTime,
      title: act.title,
      description: act.description,
      kind: "activity",
      attractionId: act.attractionId,
      category: act.category,
      location: act.location,
      visitDurationHours: act.visitDurationHours,
      travelInfo: act.travelInfo,
      estimatedCost: act.estimatedCost,
      attractionFeeStatus: "priced",
      matchedInterests: act.matchedInterests || [],
      matchesRequestedInterest: act.matchesRequestedInterest === true,
      suggestedTime: true,
    };
    if (idx === 0) event.isPrimary = true;
    schedule.push(event);
  });

  if (normalizedActivities.length <= 2) {
    schedule.push({
      startTime: "12:30 PM",
      endTime: "1:30 PM",
      title: "Lunch & Midday Break",
      description: "Enjoy an authentic Nepali lunch near your midday stop.",
      kind: "meal",
    });
  }

  schedule.push({
    startTime: "7:00 PM",
    endTime: "8:00 PM",
    title: "Dinner",
    description: "Enjoy dinner at your hotel or try a recommended local specialty restaurant.",
    kind: "meal",
  });

  return { activities: normalizedActivities, schedule };
};

const parseAmenitiesList = (raw) => {
  if (Array.isArray(raw)) {
    return raw.filter((a) => typeof a === "string" && a.trim()).map((a) => a.trim()).slice(0, 8);
  }
  if (typeof raw === "string" && raw.trim().startsWith("[")) {
    try {
      const parsed = JSON.parse(raw.replace(/'/g, "\""));
      if (Array.isArray(parsed)) {
        return parsed.filter((a) => typeof a === "string" && a.trim()).map((a) => a.trim()).slice(0, 8);
      }
    } catch {
      return [];
    }
  }
  return [];
};

const allocateFareAcrossLegs = (existingLegs, oneWayFarePerPerson, fareType) => {
  const distances = existingLegs.map((leg) => {
    const d = Number(leg?.distance_km);
    return Number.isFinite(d) && d > 0 ? d : 0;
  });
  const totalDist = distances.reduce((s, d) => s + d, 0);
  const count = existingLegs.length;

  let assignedSum = 0;
  return existingLegs.map((leg, index) => {
    let legFare;
    if (index === count - 1) {
      legFare = Math.max(0, Math.round(oneWayFarePerPerson - assignedSum));
    } else if (totalDist > 0) {
      legFare = Math.round((oneWayFarePerPerson * distances[index]) / totalDist);
    } else {
      legFare = Math.round(oneWayFarePerPerson / count);
    }
    assignedSum += legFare;
    return {
      ...leg,
      fare_npr: legFare,
      fare_type: fareType,
      estimated: true,
    };
  });
};

const invokePricingModel = async ({ userPrompt, systemPrompt, generateResult, generateText }) => {
  const options = {
    systemPrompt,
    temperature: 0.2,
    maxOutputTokens: 2200,
    json: true,
  };

  if (typeof generateResult === "function") {
    const res = await generateResult(userPrompt, options);
    if (res && typeof res === "object" && !Array.isArray(res) && "text" in res) {
      return res;
    }
    return { text: String(res ?? ""), provider: "custom", model: "injected" };
  }

  if (typeof generateText === "function") {
    const res = await generateText(userPrompt, options);
    if (res && typeof res === "object" && !Array.isArray(res) && "text" in res) {
      return res;
    }
    return { text: String(res ?? ""), provider: "custom", model: "injected" };
  }

  return generateAssistantResult(userPrompt, options);
};

const buildActivityLookup = (activityPrices) => {
  const byId = new Map();
  const byTitle = new Map();
  const entries = [];

  for (const item of Array.isArray(activityPrices) ? activityPrices : []) {
    if (!item || typeof item !== "object") continue;
    const parsedCost = parseNprNumber(item.estimatedCostNpr ?? item.estimated_cost_npr ?? item.cost_npr);
    if (parsedCost === null || parsedCost < 0) continue;

    const idKey = item.attractionId !== undefined && item.attractionId !== null
      ? String(item.attractionId).trim().toLowerCase()
      : "";
    const titleKey = normalizeKey(item.title || item.attraction_name || "");

    if (idKey) byId.set(idKey, item);
    if (titleKey) byTitle.set(titleKey, item);
    if (titleKey.length >= 5) entries.push({ titleKey, item });
  }

  const findMatch = (attractionId, title) => {
    const idKey = attractionId !== undefined && attractionId !== null
      ? String(attractionId).trim().toLowerCase()
      : "";
    if (idKey && byId.has(idKey)) return byId.get(idKey);

    const titleKey = normalizeKey(title);
    if (titleKey && byTitle.has(titleKey)) return byTitle.get(titleKey);

    if (titleKey.length >= 5) {
      const sub = entries.find(
        (entry) => titleKey.includes(entry.titleKey) || entry.titleKey.includes(titleKey),
      );
      if (sub) return sub.item;
    }
    return null;
  };

  return { findMatch };
};

const buildFoodLookup = (localFoodPrices) => {
  const byName = new Map();
  const entries = [];
  for (const item of Array.isArray(localFoodPrices) ? localFoodPrices : []) {
    if (!item || typeof item !== "object") continue;
    const key = normalizeKey(item.name || item.food_name || "");
    if (!key) continue;
    byName.set(key, item);
    if (key.length >= 4) entries.push({ key, item });
  }
  return (name) => {
    const key = normalizeKey(name);
    if (!key) return null;
    if (byName.has(key)) return byName.get(key);
    if (key.length >= 4) {
      const sub = entries.find((entry) => key.includes(entry.key) || entry.key.includes(key));
      if (sub) return sub.item;
    }
    return null;
  };
};

const normalizeUpgradeOption = (item, travelers, destination, fallbackCostPerPerson) => {
  const title = String(item?.title || `${destination} Experience Upgrade`).trim();
  const category = String(item?.category || "Experience Upgrade").trim();
  const costPerPerson = sanitizePrice(item?.costPerPersonNpr ?? item?.cost_per_person_npr, 100, 100000, fallbackCostPerPerson);
  const totalCost = Math.round(costPerPerson * travelers);
  const msg = String(
    item?.message ||
      item?.recommendation_text ||
      `Add ${title} (${category}) for ~NPR ${totalCost.toLocaleString("en-US")} total for ${travelers} traveler${travelers > 1 ? "s" : ""}.`,
  ).trim();
  const description = String(
    item?.description || `${category} upgrade option in ${destination}.`,
  ).trim();

  return {
    title,
    category,
    cost_per_person_npr: costPerPerson,
    total_cost_npr: totalCost,
    message: msg,
    recommendation_text: msg,
    description,
  };
};

const normalizeSaverOption = (item, travelers, destination, fallbackSavings) => {
  const title = String(item?.title || `Budget Alternative in ${destination}`).trim();
  const category = String(item?.category || "Cost Saver").trim();
  const savingsNpr = sanitizePrice(item?.savingsNpr ?? item?.savings_npr, 100, 100000, fallbackSavings);
  const costPerPerson = sanitizePrice(item?.costPerPersonNpr ?? item?.cost_per_person_npr, 0, 100000, 500);
  const msg = String(
    item?.message ||
      item?.recommendation_text ||
      `Save ~NPR ${savingsNpr.toLocaleString("en-US")} by choosing ${title} (${category}).`,
  ).trim();
  const description = String(
    item?.description || `Budget-friendly ${category.toLowerCase()} option in ${destination}.`,
  ).trim();

  return {
    title,
    category,
    savings_npr: savingsNpr,
    cost_per_person_npr: costPerPerson,
    total_cost_npr: Math.round(costPerPerson * travelers),
    message: msg,
    recommendation_text: msg,
    description,
  };
};

export const enrichTripWithAiModels = async (
  tripDoc,
  payload = {},
  { generateText, generateResult } = {},
) => {
  if (!tripDoc || typeof tripDoc !== "object") return tripDoc;

  const days = Array.isArray(tripDoc.days) ? tripDoc.days : [];
  const transport =
    tripDoc.aiResult?.transportation ||
    tripDoc.aiResult?.final_itinerary?.transportation ||
    {};
  const accommodation =
    tripDoc.aiResult?.accommodation ||
    tripDoc.aiResult?.final_itinerary?.accommodation ||
    {};

  const origin = String(payload.origin || tripDoc.preferences?.origin || transport.origin || "Kathmandu").trim();
  const destination = String(tripDoc.destination || payload.destination || "Pokhara").trim();
  const season = String(payload.season || tripDoc.preferences?.season || "autumn").trim();
  const totalDays = Math.max(1, Number(tripDoc.totalDays || payload.number_of_days || days.length || 1));
  const nights =
    Number.isFinite(Number(accommodation.nights)) && Number(accommodation.nights) > 0
      ? Math.round(Number(accommodation.nights))
      : Math.max(1, totalDays - 1);
  const travelers = Math.max(1, Number(payload.travelers || tripDoc.preferences?.travelers || 1));
  const rooms =
    Number.isFinite(Number(accommodation.rooms)) && Number(accommodation.rooms) > 0
      ? Math.round(Number(accommodation.rooms))
      : Number.isFinite(Number(payload.rooms)) && Number(payload.rooms) > 0
        ? Math.round(Number(payload.rooms))
        : Math.max(1, Math.ceil(travelers / 2));
  const requestedBudget = Number(payload.budget || tripDoc.preferences?.budget || 0);
  const fareType = String(payload.fare_type || tripDoc.preferences?.fare_type || transport.fare_type || "normal");
  const travelType = String(payload.travel_type || tripDoc.travelType || tripDoc.preferences?.travel_type || "general");
  const interests = Array.isArray(payload.interests)
    ? payload.interests
    : Array.isArray(tripDoc.preferences?.interests)
      ? tripDoc.preferences.interests
      : [];

  // Build NON-PRICE metadata so the LLM estimates fresh Nepal market prices without dataset bias.
  const accommodationContext = {
    hotelName: accommodation.hotel_name || accommodation.name || null,
    roomName: accommodation.room_name || null,
    bedType: accommodation.bed_type || null,
    city: accommodation.city || destination,
    starRating: accommodation.star_rating ?? null,
    reviewRating: accommodation.review_rating ?? null,
    capacityPerRoom: accommodation.capacity_per_room ?? accommodation.capacity ?? null,
    rooms,
    nights,
    amenities: parseAmenitiesList(accommodation.amenities),
  };

  const rawDist = Number(transport.total_distance_km);
  const transportationContext = {
    origin,
    destination,
    fareType,
    distanceKm: Number.isFinite(rawDist) && rawDist > 0 ? rawDist : null,
    locations:
      Array.isArray(transport.locations) && transport.locations.length
        ? transport.locations
        : [origin, destination],
    transportType: transport.transport_type || null,
  };

  const allActivities = [];
  const sparseDays = [];
  const existingTitles = new Set();
  let baseCoords = {
    latitude: Number(payload.user_latitude) || 27.7172,
    longitude: Number(payload.user_longitude) || 85.324,
  };

  for (const day of days) {
    const acts = Array.isArray(day.activities) ? day.activities : [];
    for (const act of acts) {
      if (act?.title) existingTitles.add(String(act.title).toLowerCase());
      if (
        Number.isFinite(act?.coordinates?.latitude) &&
        Number.isFinite(act?.coordinates?.longitude)
      ) {
        baseCoords = {
          latitude: act.coordinates.latitude,
          longitude: act.coordinates.longitude,
        };
      }
      allActivities.push({
        attractionId: String(act.attractionId ?? act.title ?? ""),
        title: String(act.title || "Attraction").trim(),
        category: act.category || "Sightseeing",
        location: act.location || destination,
        visitDurationHours: Number.isFinite(Number(act.visitDurationHours))
          ? Number(act.visitDurationHours)
          : null,
      });
    }
    if (acts.length < 3) {
      sparseDays.push({
        day: day.day,
        neededCount: 3 - acts.length,
        currentActivities: acts.map((a) => a.title),
      });
    }
  }

  const rawRestaurants =
    Array.isArray(tripDoc.restaurants) && tripDoc.restaurants.length
      ? tripDoc.restaurants
      : Array.isArray(tripDoc.aiResult?.local_foods) && tripDoc.aiResult.local_foods.length
        ? tripDoc.aiResult.local_foods
        : Array.isArray(tripDoc.aiResult?.final_itinerary?.local_foods)
          ? tripDoc.aiResult.final_itinerary.local_foods
          : [];

  const localFoodsContext = rawRestaurants.map((food) => ({
    name: String(food.name || food.food_name || "Local Specialty").trim(),
    cuisine: food.cuisine || food.food_type || null,
    mealType: food.meal_type || null,
    experienceType: food.experience_type || null,
    location: food.location || food.destination_name || destination,
  }));

  const systemPrompt =
    "You are an expert Nepal travel pricing specialist for Smart Trip AI. Return ONLY valid JSON matching outputSchema with realistic current Nepal market prices in NPR for domestic/general travelers based on destination, season, hotel/room tier, transport route/fare class, activities, and dishes. Never use arbitrary placeholder values or leave NPR fields null or empty. Use 0 only for genuinely free viewpoints, walks, or public shrines.";

  const promptPayload = {
    task: "Provide accurate, realistic current Nepal market prices in NPR for every trip component: accommodation, intercity and local transportation, daily meals, miscellaneous expenses, every scheduled activity, local food dishes, any sparse-day extra activities, and budget intelligence recommendations.",
    trip: {
      origin,
      destination,
      season,
      totalDays,
      nights,
      travelers,
      rooms,
      requestedBudgetNpr: requestedBudget > 0 ? requestedBudget : null,
      fareType,
      travelType,
      interests,
    },
    accommodationContext,
    transportationContext,
    activities: allActivities,
    localFoods: localFoodsContext,
    ...(sparseDays.length > 0 ? { sparseDays } : {}),
    outputSchema: {
      accommodation: {
        price_per_night_npr: "positive number (NPR per room per night for this hotel/room tier)",
        tier: "string (e.g. budget, standard, mid-range, boutique, luxury)",
        pricing_note: "short rationale",
      },
      transport: {
        one_way_fare_per_person_npr: "positive number (realistic one-way NPR fare per person)",
        local_transport_per_person_per_day_npr: "non-negative number (local taxi/bus/jeep NPR per person per day)",
        total_distance_km: "positive number (approximate road km)",
        transport_type: "string (e.g. tourist_bus, deluxe_bus, jeep, local_transit)",
        route_summary: "string",
      },
      food: {
        cost_per_person_per_day_npr: "positive number (realistic NPR per person per day for 3 meals in destination)",
        pricing_note: "short rationale",
      },
      miscellaneous: {
        cost_per_person_per_day_npr: "non-negative number (snacks, water, tips, minor extras per person per day)",
        pricing_note: "short rationale",
      },
      activityPrices: [
        {
          attractionId: "matching attractionId from activities list",
          title: "matching activity title",
          estimatedCostNpr: "non-negative number (NPR entry/activity fee per person; 0 if genuinely free)",
          description: "concise 1-2 sentence travel description",
        },
      ],
      localFoodPrices: [
        {
          name: "matching dish name from localFoods list",
          minCostNpr: "positive number in NPR",
          maxCostNpr: "positive number in NPR",
          avgCostNpr: "positive number in NPR",
        },
      ],
      ...(sparseDays.length > 0
        ? {
            extraActivitiesByDay: [
              {
                day: "number",
                activities: [
                  {
                    title: "real attraction or activity name in or near destination",
                    category: "string",
                    description: "1-2 sentence description",
                    estimatedCostNpr: "non-negative number in NPR per person",
                    startTime: "e.g. 2:00 PM",
                    endTime: "e.g. 3:30 PM",
                  },
                ],
              },
            ],
          }
        : {}),
      budgetIntelligence: {
        upgradeOptions: [
          {
            title: "string",
            category: "string",
            costPerPersonNpr: "positive number",
            message: "concise actionable upgrade tip with NPR figure",
            description: "short detail",
          },
        ],
        cheaperAlternatives: [
          {
            title: "string",
            category: "string",
            savingsNpr: "positive number (total group savings in NPR)",
            costPerPersonNpr: "non-negative number",
            message: "concise cost-saving tip with NPR savings",
            description: "short detail",
          },
        ],
      },
    },
  };

  let llmPricing = null;
  let llmMeta = null;
  try {
    const response = await invokePricingModel({
      userPrompt: JSON.stringify(promptPayload),
      systemPrompt,
      generateResult,
      generateText,
    });
    if (response?.text) {
      llmPricing = parseJsonObject(response.text);
      if (llmPricing) {
        llmMeta = {
          provider: response.provider || "llm",
          model: response.model || "configured",
        };
      }
    }
  } catch {
    llmPricing = null;
  }

  const usedLlmPricing = Boolean(llmPricing);
  const pricingSourceLabel = usedLlmPricing
    ? (llmMeta?.provider && llmMeta?.model && llmMeta.provider !== "custom"
        ? `LLM Pricing (${llmMeta.provider}: ${llmMeta.model})`
        : "LLM Pricing (Gemini/Qwen)")
    : "Nepal Market Fallback Estimate (LLM unavailable)";

  if (process.env.NODE_ENV !== "production") {
    if (usedLlmPricing) {
      console.info(`[pricing] enriched ${destination} trip using ${pricingSourceLabel}`);
    } else {
      console.warn(`[pricing] LLM pricing unavailable for ${destination}; using Nepal market fallback`);
    }
  }

  // 1. Accommodation Pricing (preserve all non-price metadata; overwrite prices)
  const pricePerNight = sanitizePrice(
    llmPricing?.accommodation?.price_per_night_npr,
    500,
    100000,
    fallbackHotelPricePerNight(destination, travelType),
  );
  const nightlyCost = Math.round(pricePerNight * rooms);
  const totalAccommodationCost = Math.round(nightlyCost * nights);

  const hasAccommodationObj =
    Boolean(tripDoc.aiResult?.accommodation && typeof tripDoc.aiResult.accommodation === "object") ||
    Boolean(tripDoc.aiResult?.final_itinerary?.accommodation && typeof tripDoc.aiResult.final_itinerary.accommodation === "object");

  if (hasAccommodationObj) {
    const enrichedAccommodation = {
      ...accommodation,
      rooms,
      nights,
      price_per_night_npr: pricePerNight,
      nightly_cost_npr: nightlyCost,
      total_cost_npr: totalAccommodationCost,
      price_source: pricingSourceLabel,
      ...(typeof llmPricing?.accommodation?.pricing_note === "string" && llmPricing.accommodation.pricing_note.trim()
        ? { pricing_note: llmPricing.accommodation.pricing_note.trim() }
        : {}),
    };
    if (tripDoc.aiResult) {
      tripDoc.aiResult.accommodation = enrichedAccommodation;
      if (tripDoc.aiResult.final_itinerary) {
        tripDoc.aiResult.final_itinerary.accommodation = enrichedAccommodation;
      }
      if (tripDoc.aiResult.budget_optimization?.accommodation) {
        tripDoc.aiResult.budget_optimization.accommodation = {
          ...tripDoc.aiResult.budget_optimization.accommodation,
          rooms,
          nights,
          price_per_night_npr: pricePerNight,
          total_cost_npr: totalAccommodationCost,
          price_source: pricingSourceLabel,
        };
      }
      if (tripDoc.aiResult.budget_optimization?.itinerary?.budget_optimization?.accommodation) {
        tripDoc.aiResult.budget_optimization.itinerary.budget_optimization.accommodation = {
          ...tripDoc.aiResult.budget_optimization.itinerary.budget_optimization.accommodation,
          rooms,
          nights,
          price_per_night_npr: pricePerNight,
          total_cost_npr: totalAccommodationCost,
          price_source: pricingSourceLabel,
        };
      }
    }
  }

  // 2. Transportation Pricing (always overwrite dataset fares)
  const isSamePlace = Boolean(normalizePlace(origin) && normalizePlace(origin) === normalizePlace(destination));
  const fallbackTransport = estimateFallbackTransportFare(origin, destination, fareType, isSamePlace);
  const oneWayFarePerPerson = sanitizePrice(
    llmPricing?.transport?.one_way_fare_per_person_npr ?? llmPricing?.transport?.total_fare_npr,
    50,
    50000,
    fallbackTransport.fareNpr,
  );
  const localPerPersonPerDay = sanitizePrice(
    llmPricing?.transport?.local_transport_per_person_per_day_npr,
    0,
    15000,
    fallbackLocalTransportPerDay(destination),
  );
  const roundTripIntercity = isSamePlace ? 0 : oneWayFarePerPerson * 2 * travelers;
  const localTransitCost = localPerPersonPerDay * travelers * totalDays;
  const totalTransportCost = Math.round(
    isSamePlace ? Math.max(localTransitCost, oneWayFarePerPerson * travelers) : roundTripIntercity + localTransitCost,
  );

  const llmDist = parseNprNumber(llmPricing?.transport?.total_distance_km);
  const distanceKm =
    Number.isFinite(rawDist) && rawDist > 0
      ? Number(rawDist.toFixed(1))
      : llmDist !== null && llmDist > 0
        ? Number(llmDist.toFixed(1))
        : fallbackTransport.distanceKm;

  const transportType =
    typeof llmPricing?.transport?.transport_type === "string" && llmPricing.transport.transport_type.trim()
      ? llmPricing.transport.transport_type.trim()
      : typeof transport.transport_type === "string" && transport.transport_type.trim()
        ? transport.transport_type.trim()
        : fallbackTransport.transportType;

  const sourceType = usedLlmPricing ? "llm_estimated_fare" : "nepal_market_fallback_fare";
  const existingLegs = Array.isArray(transport.legs) && transport.legs.length > 0 ? transport.legs : null;
  const legs = existingLegs
    ? allocateFareAcrossLegs(existingLegs, oneWayFarePerPerson, fareType)
    : [
        {
          origin,
          destination,
          route:
            llmPricing?.transport?.route_summary ||
            `${origin} to ${destination} (${transportType.replaceAll("_", " ")})`,
          distance_km: distanceKm,
          fare_npr: oneWayFarePerPerson,
          fare_type: fareType,
          estimated: true,
        },
      ];

  const enrichedTransport = {
    ...transport,
    origin,
    destination,
    locations: transportationContext.locations,
    transport_type: transportType,
    source_type: sourceType,
    price_source: pricingSourceLabel,
    estimated: true,
    fare_available: true,
    fare_type: fareType,
    total_legs: legs.length,
    total_distance_km: distanceKm,
    total_fare_npr: oneWayFarePerPerson,
    round_trip_fare_per_person_npr: isSamePlace ? oneWayFarePerPerson : oneWayFarePerPerson * 2,
    local_transport_per_person_per_day_npr: localPerPersonPerDay,
    total_trip_transport_npr: totalTransportCost,
    legs,
  };

  if (tripDoc.aiResult) {
    tripDoc.aiResult.transportation = enrichedTransport;
    if (tripDoc.aiResult.final_itinerary) {
      tripDoc.aiResult.final_itinerary.transportation = enrichedTransport;
    }
    const updateBoTransport = (targetBo) => {
      if (!targetBo || typeof targetBo !== "object") return;
      if (targetBo.transportation && typeof targetBo.transportation === "object") {
        targetBo.transportation = {
          ...targetBo.transportation,
          transport_type: transportType,
          source_type: sourceType,
          price_source: pricingSourceLabel,
          fare_type: fareType,
          origin,
          destination,
          distance_km: distanceKm,
          fare_per_person_npr: oneWayFarePerPerson,
          travelers,
          total_cost_npr: totalTransportCost,
        };
      }
    };
    updateBoTransport(tripDoc.aiResult.budget_optimization);
    updateBoTransport(tripDoc.aiResult.budget_optimization?.itinerary?.budget_optimization);
  }

  // 3. Enrich Sparse Days (< 3 activities) with Additional Destination Activities
  const llmExtraActivityIds = new Set();
  if (sparseDays.length > 0) {
    const llmExtraByDay = new Map(
      (Array.isArray(llmPricing?.extraActivitiesByDay) ? llmPricing.extraActivitiesByDay : []).map(
        (entry) => [Number(entry.day), Array.isArray(entry.activities) ? entry.activities : []],
      ),
    );
    const fallbackPool = buildFallbackActivitiesForDestination(destination, existingTitles, baseCoords);
    let fallbackCursor = 0;

    for (const day of days) {
      if (!Array.isArray(day.activities)) day.activities = [];
      const needed = Math.max(0, 3 - day.activities.length);
      if (needed === 0) continue;

      const llmCandidates = llmExtraByDay.get(Number(day.day)) || [];
      for (let i = 0; i < needed; i += 1) {
        const llmAct = llmCandidates[i];
        const fbAct = fallbackPool[fallbackCursor % Math.max(1, fallbackPool.length)];
        fallbackCursor += 1;

        const chosenTitle =
          llmAct?.title && !existingTitles.has(String(llmAct.title).toLowerCase())
            ? String(llmAct.title).trim()
            : fbAct?.title || `${destination} Cultural & Scenic Stop ${day.day}-${i + 1}`;
        existingTitles.add(chosenTitle.toLowerCase());

        const chosenCategory = String(llmAct?.category || fbAct?.category || "Local Experience").trim();
        const fallbackActCost = fbAct?.estimatedCost ?? estimateCategoryCostNpr(chosenTitle, chosenCategory);
        const hasLlmExtraPrice = llmAct && parseNprNumber(llmAct.estimatedCostNpr) !== null;
        const chosenCost = hasLlmExtraPrice
          ? sanitizePrice(llmAct.estimatedCostNpr, 0, 50000, fallbackActCost)
          : fallbackActCost;

        const defaultSlots = [
          { startTime: "9:00 AM", endTime: "10:30 AM" },
          { startTime: "11:00 AM", endTime: "12:30 PM" },
          { startTime: "2:00 PM", endTime: "3:30 PM" },
          { startTime: "4:00 PM", endTime: "5:30 PM" },
        ];
        const slot = defaultSlots[day.activities.length] || { startTime: "4:00 PM", endTime: "5:30 PM" };
        const attractionId = `AI_ENRICHED_D${day.day}_${i + 1}`;
        if (hasLlmExtraPrice) llmExtraActivityIds.add(attractionId);

        day.activities.push({
          startTime: llmAct?.startTime || slot.startTime,
          endTime: llmAct?.endTime || slot.endTime,
          title: chosenTitle,
          description:
            llmAct?.description ||
            fbAct?.description ||
            `Explore ${chosenTitle}, a popular ${chosenCategory.toLowerCase()} highlight in ${destination}.`,
          location: `${chosenTitle}, ${destination}`,
          attractionId,
          category: chosenCategory,
          coordinates: fbAct?.coordinates || {
            latitude: Number((baseCoords.latitude + (i + 1) * 0.003).toFixed(5)),
            longitude: Number((baseCoords.longitude + (i + 1) * 0.003).toFixed(5)),
          },
          recommendationScore: 0.78,
          visitDurationHours: 1.5,
          distanceFromPreviousKm: 1.8,
          travelTimeHours: 0.25,
          matchedInterests: fbAct?.matchedInterests || interests.slice(0, 2),
          matchesRequestedInterest: true,
          attractionFeeStatus: "priced",
          estimatedCost: chosenCost,
        });
      }

      const rebuilt = rebuildDayScheduleFromActivities(day.activities);
      day.activities = rebuilt.activities;
      day.schedule = rebuilt.schedule;
    }
  }

  // 4. Price ALL Activities Across ALL Days via LLM (replacing dataset/corrupt costs)
  const activityLookup = buildActivityLookup(llmPricing?.activityPrices);
  const resolvedCostByActId = new Map();
  const resolvedCostByActTitle = new Map();

  for (const day of days) {
    for (const act of day.activities || []) {
      const matchedLlm = activityLookup.findMatch(act.attractionId, act.title);
      const fallbackActCost = estimateCategoryCostNpr(act.title, act.category);
      let resolvedCost;
      if (matchedLlm) {
        resolvedCost = sanitizePrice(
          matchedLlm.estimatedCostNpr ?? matchedLlm.estimated_cost_npr ?? matchedLlm.cost_npr,
          0,
          50000,
          fallbackActCost,
        );
      } else if (llmExtraActivityIds.has(String(act.attractionId))) {
        resolvedCost = sanitizePrice(act.estimatedCost, 0, 50000, fallbackActCost);
      } else {
        resolvedCost = fallbackActCost;
      }

      act.estimatedCost = resolvedCost;
      act.attractionFeeStatus = "priced";
      if (
        matchedLlm?.description &&
        (!act.description || /trained destination catalog|dataset/i.test(act.description))
      ) {
        act.description = String(matchedLlm.description).trim();
      }

      if (act.attractionId !== undefined && act.attractionId !== null) {
        resolvedCostByActId.set(String(act.attractionId).trim().toLowerCase(), resolvedCost);
      }
      if (act.title) {
        resolvedCostByActTitle.set(normalizeKey(act.title), resolvedCost);
      }
    }

    if (Array.isArray(day.schedule)) {
      const actById = new Map((day.activities || []).map((a) => [String(a.attractionId), a]));
      const actByTitle = new Map((day.activities || []).map((a) => [normalizeKey(a.title), a]));
      for (const event of day.schedule) {
        if (event.kind === "activity") {
          const linked =
            actById.get(String(event.attractionId)) ||
            actByTitle.get(normalizeKey(event.title));
          if (linked) {
            event.estimatedCost = linked.estimatedCost;
            event.attractionFeeStatus = "priced";
          }
        }
      }
    }
  }

  // Mirror updated activity prices back onto aiResult.final_itinerary.days and recommendations
  if (Array.isArray(tripDoc.aiResult?.final_itinerary?.days)) {
    for (const aiDay of tripDoc.aiResult.final_itinerary.days) {
      for (const item of aiDay?.items || []) {
        const idKey = String(item.attraction_id ?? item.id ?? "").trim().toLowerCase();
        const titleKey = normalizeKey(item.attraction_name || item.title || "");
        const matchedCost =
          resolvedCostByActId.get(idKey) ??
          resolvedCostByActTitle.get(titleKey) ??
          (() => {
            const m = activityLookup.findMatch(idKey, item.attraction_name || item.title);
            return m
              ? sanitizePrice(m.estimatedCostNpr ?? m.estimated_cost_npr, 0, 50000, estimateCategoryCostNpr(item.attraction_name, item.category))
              : estimateCategoryCostNpr(item.attraction_name, item.category);
          })();
        item.estimated_cost_npr = matchedCost;
        item.entry_fee_npr = matchedCost;
        item.price_source = pricingSourceLabel;
      }
    }
  }
  if (Array.isArray(tripDoc.aiResult?.activities?.recommendations)) {
    for (const rec of tripDoc.aiResult.activities.recommendations) {
      const idKey = String(rec.attraction_id ?? rec.id ?? "").trim().toLowerCase();
      const titleKey = normalizeKey(rec.attraction_name || rec.name || rec.title || "");
      const matchedCost =
        resolvedCostByActId.get(idKey) ??
        resolvedCostByActTitle.get(titleKey) ??
        (() => {
          const m = activityLookup.findMatch(idKey, rec.attraction_name || rec.name || rec.title);
          return m
            ? sanitizePrice(m.estimatedCostNpr ?? m.estimated_cost_npr, 0, 50000, estimateCategoryCostNpr(rec.attraction_name || rec.name, rec.category))
            : estimateCategoryCostNpr(rec.attraction_name || rec.name, rec.category);
        })();
      rec.estimated_cost_npr = matchedCost;
      rec.entry_fee_npr = matchedCost;
      rec.price_source = pricingSourceLabel;
    }
  }

  const totalAttractionsCostPerPerson = days.reduce(
    (sum, day) =>
      sum +
      (day.activities || []).reduce(
        (daySum, act) =>
          daySum +
          (Number.isFinite(Number(act.estimatedCost)) && Number(act.estimatedCost) >= 0
            ? Number(act.estimatedCost)
            : 0),
        0,
      ),
    0,
  );
  const totalAttractionsCost = Math.round(totalAttractionsCostPerPerson * travelers);

  // 5. Food & Local Dishes Pricing (always replace dataset prices)
  const foodPerPersonPerDay = sanitizePrice(
    llmPricing?.food?.cost_per_person_per_day_npr,
    300,
    15000,
    fallbackFoodPerPersonPerDay(destination, travelType),
  );
  const totalFoodCost = Math.round(foodPerPersonPerDay * travelers * totalDays);

  const findFoodMatch = buildFoodLookup(llmPricing?.localFoodPrices);
  const updateDishList = (list) =>
    list.map((food) => {
      const dishName = String(food.name || food.food_name || "Local Specialty").trim();
      const matched = findFoodMatch(dishName);
      const fbDish = fallbackDishCosts(food);
      const rawMin = sanitizePrice(matched?.minCostNpr ?? matched?.min_cost_npr, 50, 15000, fbDish.min);
      const rawMax = sanitizePrice(matched?.maxCostNpr ?? matched?.max_cost_npr, 50, 15000, fbDish.max);
      const rawAvg = sanitizePrice(
        matched?.avgCostNpr ?? matched?.avg_cost_npr,
        50,
        15000,
        matched ? Math.round((rawMin + rawMax) / 2) : fbDish.avg,
      );
      const low = Math.min(rawMin, rawMax, rawAvg);
      const high = Math.max(rawMin, rawMax, rawAvg);
      const mid = Math.min(high, Math.max(low, rawAvg));
      return {
        ...food,
        estimated_cost_npr: mid,
        priceRange: `NPR ${low} - ${high}`,
        price_source: pricingSourceLabel,
      };
    });

  if (rawRestaurants.length > 0) {
    const pricedDishes = updateDishList(rawRestaurants);
    tripDoc.restaurants = pricedDishes;
    if (tripDoc.aiResult) {
      tripDoc.aiResult.local_foods = pricedDishes;
      if (tripDoc.aiResult.final_itinerary) {
        tripDoc.aiResult.final_itinerary.local_foods = pricedDishes;
      }
    }
  }

  // 6. Miscellaneous Costs
  const miscPerPersonPerDay = sanitizePrice(
    llmPricing?.miscellaneous?.cost_per_person_per_day_npr,
    0,
    10000,
    300,
  );
  const totalMiscCost = Math.round(miscPerPersonPerDay * travelers * totalDays);

  // 7. Recompute Exact Totals Across All Budget Structures
  const componentsTotal = Math.round(
    totalAccommodationCost + totalFoodCost + totalTransportCost + totalAttractionsCost + totalMiscCost,
  );

  const budgetSnapshot = {
    accommodation: totalAccommodationCost,
    food: totalFoodCost,
    transport: totalTransportCost,
    attractions: totalAttractionsCost,
    miscellaneous: totalMiscCost,
    total: componentsTotal,
  };

  tripDoc.budgetBreakdown = {
    ...(tripDoc.budgetBreakdown && typeof tripDoc.budgetBreakdown === "object" ? tripDoc.budgetBreakdown : {}),
    ...budgetSnapshot,
    attractions_cost_status: "complete",
    unpriced_attraction_ids: [],
  };
  tripDoc.estimatedBudget = componentsTotal;
  tripDoc.budgetAllocation = { ...budgetSnapshot };

  const remainingVsRequested = requestedBudget > 0 ? Math.max(0, Math.round(requestedBudget - componentsTotal)) : 0;
  const overRequested = requestedBudget > 0 ? Math.max(0, Math.round(componentsTotal - requestedBudget)) : 0;

  if (tripDoc.aiResult?.budget_optimization) {
    const syncBo = (bo) => {
      if (!bo || typeof bo !== "object") return;
      bo.baseline_budget = {
        ...(bo.baseline_budget && typeof bo.baseline_budget === "object" ? bo.baseline_budget : {}),
        ...budgetSnapshot,
      };
      bo.optimized_budget = { ...budgetSnapshot };
      bo.remaining_budget = remainingVsRequested;
      bo.remaining_budget_npr = remainingVsRequested;
      if (bo.budget_flexibility && typeof bo.budget_flexibility === "object") {
        bo.budget_flexibility.estimated_total_npr = componentsTotal;
        bo.budget_flexibility.estimated_over_requested_npr = overRequested;
      }
    };
    syncBo(tripDoc.aiResult.budget_optimization);
    syncBo(tripDoc.aiResult.budget_optimization.itinerary?.budget_optimization);
    if (tripDoc.aiResult.budget_optimization.itinerary?.budget_flexibility) {
      tripDoc.aiResult.budget_optimization.itinerary.budget_flexibility.estimated_total_npr = componentsTotal;
      tripDoc.aiResult.budget_optimization.itinerary.budget_flexibility.estimated_over_requested_npr = overRequested;
    }
  }
  if (tripDoc.aiResult?.final_itinerary?.budget_flexibility) {
    tripDoc.aiResult.final_itinerary.budget_flexibility.estimated_total_npr = componentsTotal;
    tripDoc.aiResult.final_itinerary.budget_flexibility.estimated_over_requested_npr = overRequested;
  }

  // 8. Budget Intelligence & Recommendations (never leave stale dataset numbers)
  const withinBudget = requestedBudget > 0 ? componentsTotal <= requestedBudget : true;
  const biStatus = withinBudget ? "within_budget" : "slightly_over_budget";
  const biSummary =
    requestedBudget > 0
      ? withinBudget
        ? `Your LLM-estimated trip cost (NPR ${componentsTotal.toLocaleString("en-US")}) is within your NPR ${Math.round(requestedBudget).toLocaleString("en-US")} budget with NPR ${remainingVsRequested.toLocaleString("en-US")} remaining.`
        : `Your LLM-estimated trip cost (NPR ${componentsTotal.toLocaleString("en-US")}) is NPR ${overRequested.toLocaleString("en-US")} above your requested NPR ${Math.round(requestedBudget).toLocaleString("en-US")} budget; see cheaper alternatives below.`
      : `Your LLM-estimated total trip cost is NPR ${componentsTotal.toLocaleString("en-US")} for ${totalDays} day(s) and ${travelers} traveler(s).`;

  const rawUpgrades = Array.isArray(llmPricing?.budgetIntelligence?.upgradeOptions)
    ? llmPricing.budgetIntelligence.upgradeOptions
    : [];
  const rawSavers = Array.isArray(llmPricing?.budgetIntelligence?.cheaperAlternatives)
    ? llmPricing.budgetIntelligence.cheaperAlternatives
    : [];

  let upgradeOptions = rawUpgrades
    .filter((u) => u && typeof u === "object")
    .map((u) => normalizeUpgradeOption(u, travelers, destination, 1200));

  let cheaperAlternatives = rawSavers
    .filter((s) => s && typeof s === "object")
    .map((s) => normalizeSaverOption(s, travelers, destination, Math.max(500, Math.round(componentsTotal * 0.12))));

  if (!upgradeOptions.length) {
    const stayUpgradeExtra = Math.max(1000, Math.round(pricePerNight * 0.35)) * rooms * nights;
    upgradeOptions = [
      normalizeUpgradeOption(
        {
          title: `Boutique Stay Upgrade in ${destination}`,
          category: "Accommodation Upgrade",
          costPerPersonNpr: Math.round(stayUpgradeExtra / travelers),
          message: `Add ~NPR ${stayUpgradeExtra.toLocaleString("en-US")} total to upgrade your ${nights}-night stay in ${destination} to a higher-tier boutique hotel.`,
          description: `Upgraded comfort and amenities on top of your NPR ${totalAccommodationCost.toLocaleString("en-US")} stay estimate.`,
        },
        travelers,
        destination,
        Math.round(stayUpgradeExtra / travelers),
      ),
    ];
  }

  if (!cheaperAlternatives.length) {
    const staySave = Math.max(500, Math.round(totalAccommodationCost * 0.25));
    const foodSave = Math.max(300, Math.round(totalFoodCost * 0.2));
    cheaperAlternatives = [
      normalizeSaverOption(
        {
          title: `Standard Guesthouse or Homestay in ${destination}`,
          category: "Budget Accommodation",
          savingsNpr: staySave,
          costPerPersonNpr: Math.max(500, Math.round((totalAccommodationCost - staySave) / travelers)),
          message: `Save ~NPR ${staySave.toLocaleString("en-US")} by choosing a clean standard guesthouse or homestay instead of mid-range rooms.`,
          description: `Reduces your accommodation spend from NPR ${totalAccommodationCost.toLocaleString("en-US")}.`,
        },
        travelers,
        destination,
        staySave,
      ),
      normalizeSaverOption(
        {
          title: `Local Tea-House & Street Dining in ${destination}`,
          category: "Budget Dining",
          savingsNpr: foodSave,
          costPerPersonNpr: Math.max(300, Math.round((totalFoodCost - foodSave) / travelers)),
          message: `Save ~NPR ${foodSave.toLocaleString("en-US")} by dining at authentic local eateries and tea-houses.`,
          description: `Keeps daily meals closer to NPR ${Math.max(400, Math.round(foodPerPersonPerDay * 0.8)).toLocaleString("en-US")}/person/day.`,
        },
        travelers,
        destination,
        foodSave,
      ),
    ];
  }

  const enrichedBudgetRecommendations = {
    status: biStatus,
    within_budget: withinBudget,
    summary: biSummary,
    requested_budget_npr: requestedBudget > 0 ? Math.round(requestedBudget) : componentsTotal,
    estimated_total_npr: componentsTotal,
    allocated_total_npr: componentsTotal,
    remaining_budget_npr: remainingVsRequested,
    price_source: pricingSourceLabel,
    upgrade_options: upgradeOptions.slice(0, 4),
    cheaper_alternatives: cheaperAlternatives.slice(0, 4),
  };

  tripDoc.budgetRecommendations = enrichedBudgetRecommendations;
  if (tripDoc.aiResult) {
    tripDoc.aiResult.budget_recommendations = enrichedBudgetRecommendations;
    if (tripDoc.aiResult.budget_optimization) {
      tripDoc.aiResult.budget_optimization.budget_recommendations = enrichedBudgetRecommendations;
    }
    if (tripDoc.aiResult.final_itinerary) {
      tripDoc.aiResult.final_itinerary.budget_recommendations = enrichedBudgetRecommendations;
    }
  }

  // 9. Price Source Attribution & Trip Summary
  if (tripDoc.aiResult) {
    const existingSources =
      tripDoc.aiResult.sources && typeof tripDoc.aiResult.sources === "object"
        ? tripDoc.aiResult.sources
        : {};
    tripDoc.aiResult.sources = {
      ...existingSources,
      activities: existingSources.activities || "smarttrip_recommendation_dataset",
      local_foods: existingSources.local_foods || "smarttrip_food_dataset",
      accommodation: pricingSourceLabel,
      transportation: pricingSourceLabel,
      pricing: pricingSourceLabel,
    };

    if (tripDoc.aiResult.price_sources && typeof tripDoc.aiResult.price_sources === "object") {
      tripDoc.aiResult.price_sources = {
        ...tripDoc.aiResult.price_sources,
        accommodation: pricingSourceLabel,
        transport: pricingSourceLabel,
        food_estimate: pricingSourceLabel,
        attraction_fees: pricingSourceLabel,
        miscellaneous_estimate: pricingSourceLabel,
        attraction_fee_status: "complete",
        unpriced_attraction_ids: [],
      };
    }

    if (tripDoc.aiResult.budget_optimization) {
      tripDoc.aiResult.budget_optimization.price_sources = {
        ...(tripDoc.aiResult.budget_optimization.price_sources || {}),
        accommodation: pricingSourceLabel,
        transport: pricingSourceLabel,
        food_estimate: pricingSourceLabel,
        attraction_fees: pricingSourceLabel,
        miscellaneous_estimate: pricingSourceLabel,
        attraction_fee_status: "complete",
        unpriced_attraction_ids: [],
      };
    }
  }

  const totalScheduled = days.reduce((sum, d) => sum + (d.activities?.length || 0), 0);
  const budgetSummaryNote =
    overRequested > 0
      ? ` Estimated cost is NPR ${componentsTotal.toLocaleString("en-US")}, above the requested budget.`
      : "";
  tripDoc.summary = `${tripDoc.totalDays || days.length} day itinerary with ${totalScheduled} scheduled attractions in ${destination}.${budgetSummaryNote}`;

  return tripDoc;
};
