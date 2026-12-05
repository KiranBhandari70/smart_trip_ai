// This service enriches generated trip itineraries with complete Nepal market pricing, coordinates, and full daily schedules.
// It fills sparse days with extra sightseeing stops, verifies or estimates NPR costs for hotels, DoTM bus fares,
// attractions, and local dishes, generates budget upgrade/saver tips, and scales flexible costs to fit the user's budget cap.

import { extractValidJsonString, generateAssistantResult } from "./llmService.js";
import { budgetTooLowError, maxAllowedBudget } from "../utils/tripLimits.js";

// Safely parses a JSON object from raw LLM text, stripping `<think>` tags and markdown code fences if needed.
const parseJsonObject = (text) => {
  if (!text) return null;
  if (typeof text === "object" && !Array.isArray(text)) return text;
  const extracted = extractValidJsonString(String(text));
  if (extracted) {
    try {
      const parsed = JSON.parse(extracted);
      if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) return parsed;
    } catch {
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

// Lowercases and strips non-alphanumeric characters from a title so attraction keys can be matched reliably.
const normalizeKey = (value = "") =>
  String(value)
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .trim();

// Normalizes a city or destination name (removing trailing ", Nepal") to compare origin and destination places.
const normalizePlace = (value = "") =>
  String(value)
    .toLowerCase()
    .replace(/,\s*nepal$/i, "")
    .replace(/[^a-z0-9]+/g, " ")
    .trim();

// Parses an NPR price number from numbers, "Free" labels, currency strings ("NPR 1,500"), or ranges ("200-400" -> midpoint 300).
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
  // Average low and high bounds when the dataset specifies a price range like "300 - 500".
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

// Clamps a parsed NPR price within [min, max], returning the rounded fallback price when missing or invalid.
const sanitizePrice = (value, min, max, fallback) => {
  const parsed = parseNprNumber(value);
  if (parsed === null) return Math.round(fallback);
  if (min > 0 ? parsed <= 0 : parsed < 0) return Math.round(fallback);
  return Math.round(Math.min(max, Math.max(min, parsed)));
};

// Estimates a realistic Nepal entry or activity fee in NPR based on the attraction's title and category keywords.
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

// Returns a realistic fallback nightly hotel room rate in NPR based on destination region and travel style (budget, mid-range, luxury).
const fallbackHotelPricePerNight = (destination = "", travelType = "") => {
  const typeText = String(travelType || "").toLowerCase();
  const destText = String(destination || "").toLowerCase();
  if (/luxury|premium|resort/.test(typeText)) return 7500;
  if (/budget|backpack|student/.test(typeText)) return 1800;
  if (/mustang|jomsom|muktinath|lo manthang/.test(destText)) return 2600;
  if (/pokhara|kaski|kathmandu|chitwan|sauraha|lalitpur|bhaktapur/.test(destText)) return 3000;
  return 2500;
};

// Returns a fallback daily food allowance per traveler in NPR tailored to remote mountain vs. city destinations and travel tier.
const fallbackFoodPerPersonPerDay = (destination = "", travelType = "") => {
  const typeText = String(travelType || "").toLowerCase();
  const destText = String(destination || "").toLowerCase();
  if (/luxury|premium/.test(typeText)) return 2200;
  if (/mustang|jomsom|lo manthang/.test(destText)) return 1500;
  if (/ilam|kanyam|sandakpur/.test(destText) || /budget|backpack|student/.test(typeText)) return 900;
  return 1100;
};

// Returns a fallback daily local transit cost per traveler in NPR (higher in Mustang due to mountain jeep travel).
const fallbackLocalTransportPerDay = (destination = "") => {
  const destText = String(destination || "").toLowerCase();
  if (/mustang|jomsom|lo manthang|muktinath/.test(destText)) return 500;
  return 300;
};

// Estimates min, average, and max dish prices in NPR for snacks/street food, full Thakali/set meals, or standard dishes.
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

// Estimates one-way Nepal highway fare, distance in km, and transport mode when no verified DoTM route fare is available.
const estimateFallbackTransportFare = (origin = "", destination = "", fareType = "normal", isSamePlace = false) => {
  if (isSamePlace) {
    return {
      fareNpr: 100,
      distanceKm: 10,
      transportType: "local_transit",
    };
  }
  const pair = `${origin} ${destination}`.toLowerCase();
  let baseFare = 850;
  let distanceKm = 180;
  let transportType = "bus";

  // Match major Nepal highway corridors (Mustang, Ilam, Pokhara-Kathmandu, Chitwan, and Kathmandu Valley local transit).
  if (/mustang|jomsom|muktinath|lo manthang/.test(pair)) {
    baseFare = 1950;
    distanceKm = 357;
    transportType = "bus_and_mountain_jeep";
  } else if (/ilam|kanyam|sandakpur|antu/.test(pair)) {
    baseFare = 2464;
    distanceKm = 676;
    transportType = "bus";
  } else if (/pokhara|kaski|sarangkot|begnas/.test(pair) && /kathmandu|lalitpur|bhaktapur/.test(pair)) {
    baseFare = 783;
    distanceKm = 202;
    transportType = "bus";
  } else if (/chitwan|sauraha|bharatpur|meghauli/.test(pair)) {
    baseFare = 560;
    distanceKm = 155;
    transportType = "bus";
  } else if (
    /kathmandu|lalitpur|patan|bhaktapur|nagarkot|kirtipur/.test(origin.toLowerCase()) &&
    /kathmandu|lalitpur|patan|bhaktapur|nagarkot|kirtipur/.test(destination.toLowerCase())
  ) {
    baseFare = 50;
    distanceKm = 14;
    transportType = "local_transit";
  }

  // Apply bus comfort class multiplier (old, normal, deluxe, or super_deluxe).
  const multiplier =
    fareType === "super_deluxe" ? 1.44 : fareType === "deluxe" ? 1.2 : fareType === "old" ? 0.95 : 1.0;
  return {
    fareNpr: Math.round(baseFare * multiplier),
    distanceKm,
    transportType,
  };
};

// Maps internal transport fare source codes to human-readable labels shown in the app UI.
const transportSourceLabel = (sourceType = "") => {
  switch (String(sourceType || "").trim().toLowerCase()) {
    case "dotm_official_fare":
      return "DoTM Official Fare";
    case "dotm_plus_mountain_estimate":
      return "DoTM Official Fare + Mountain Highway Estimate";
    case "google_routes_api":
      return "Google Transit API";
    case "dataset_based_estimate":
      return "DoTM Dataset Rate Estimate";
    default:
      return "Nepal Highway Fare Estimate";
  }
};

// Generates slightly offset GPS coordinates in a golden-angle spiral around a destination anchor so map pins do not overlap.
const offsetCoordinatesAround = (anchor, stepIndex) => {
  const latBase = Number.isFinite(Number(anchor?.latitude)) ? Number(anchor.latitude) : 27.7172;
  const lonBase = Number.isFinite(Number(anchor?.longitude)) ? Number(anchor.longitude) : 85.324;
  const idx = Math.max(1, Number(stepIndex) || 1);
  const angle = idx * 2.399963229728653;
  const radius = 0.0022 + (idx % 7) * 0.0011;
  return {
    latitude: Number((latBase + radius * Math.sin(angle)).toFixed(6)),
    longitude: Number((lonBase + radius * Math.cos(angle)).toFixed(6)),
  };
};

// Checks that latitude and longitude are finite numbers inside Nepal's geographic bounding box (26–31°N, 79.5–89°E).
const isValidNepalCoord = (lat, lon) =>
  Number.isFinite(lat) &&
  Number.isFinite(lon) &&
  !(lat === 0 && lon === 0) &&
  lat >= 26.0 &&
  lat <= 31.0 &&
  lon >= 79.5 &&
  lon <= 89.0;

// Parses either a 12-hour ("2:30 PM") or 24-hour ("14:30") time string into minutes after midnight.
const parseScheduleTimeToMinutes = (value) => {
  const text = String(value || "").trim();
  const match12 = text.match(/^(\d{1,2}):(\d{2})\s*(AM|PM)$/i);
  if (match12) {
    let hour = Number(match12[1]) % 12;
    if (match12[3].toUpperCase() === "PM") hour += 12;
    return hour * 60 + Number(match12[2]);
  }
  const match24 = text.match(/^(\d{1,2}):(\d{2})$/);
  if (match24) {
    return (Number(match24[1]) % 24) * 60 + Number(match24[2]);
  }
  return null;
};

// Builds curated destination-specific cultural, nature, and sightseeing stop templates to fill days that have fewer than 3 stops.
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
    {
      title: `${dest} Morning Hilltop Panorama Walk`,
      category: "Viewpoint",
      description: `Take in crisp morning mountain air and sweeping ridge views overlooking ${dest}.`,
      estimatedCost: 100,
      matchedInterests: ["scenic", "hiking"],
    },
    {
      title: `${dest} Historic Courtyard & Architecture Stroll`,
      category: "Heritage",
      description: `Discover carved wooden windows, stone spouts, and centuries-old shrines around ${dest}.`,
      estimatedCost: 200,
      matchedInterests: ["heritage", "culture"],
    },
    {
      title: `${dest} Local Tea Garden & Farm Trail`,
      category: "Nature",
      description: `Walk past terraced hillsides, gardens, and rural homesteads surrounding ${dest}.`,
      estimatedCost: 150,
      matchedInterests: ["nature", "culture"],
    },
    {
      title: `${dest} Artisan Workshop & Souvenir Lane`,
      category: "Cultural Experience",
      description: `Meet local craftspeople producing traditional pottery, weaving, or metalwork in ${dest}.`,
      estimatedCost: 250,
      matchedInterests: ["culture", "heritage"],
    },
    {
      title: `${dest} Riverside & Forest Nature Walk`,
      category: "Nature & Ecological",
      description: `Follow a tranquil riverside and woodland path rich in local birdlife near ${dest}.`,
      estimatedCost: 150,
      matchedInterests: ["nature", "wildlife"],
    },
    {
      title: `${dest} Sacred Monastery & Prayer Wheel Visit`,
      category: "Spiritual & Cultural",
      description: `Experience peaceful monastery grounds, prayer flags, and spiritual heritage in ${dest}.`,
      estimatedCost: 100,
      matchedInterests: ["culture", "religious"],
    },
    {
      title: `${dest} Culinary Alley & Local Tasting Walk`,
      category: "Food & Culture",
      description: `Sample regional snacks, spiced tea, and traditional delicacies in ${dest}'s lively bazaar.`,
      estimatedCost: 300,
      matchedInterests: ["food", "culture"],
    },
    {
      title: `${dest} Valley Ridge Hiking Loop`,
      category: "Hiking & Scenic",
      description: `Hike a gentle ridge loop connecting scenic overlooks and hillside hamlets near ${dest}.`,
      estimatedCost: 150,
      matchedInterests: ["hiking", "scenic"],
    },
    {
      title: `${dest} Cultural Museum & Folklore Gallery`,
      category: "Museum & Heritage",
      description: `Learn about regional history, traditional attire, and mountain heritage in ${dest}.`,
      estimatedCost: 250,
      matchedInterests: ["heritage", "culture"],
    },
    {
      title: `${dest} Botanical & Eco Park Visit`,
      category: "Nature & Park",
      description: `Stroll through native flora, shaded picnic lawns, and peaceful lookouts in ${dest}.`,
      estimatedCost: 150,
      matchedInterests: ["nature", "relaxation"],
    },
    {
      title: `${dest} Old Town Bazaar & Spice Walk`,
      category: "Local Experience",
      description: `Wander historic trading streets lined with brassware, spices, and local eateries in ${dest}.`,
      estimatedCost: 150,
      matchedInterests: ["culture", "food"],
    },
    {
      title: `${dest} Lakeside & Wetland Birding Spot`,
      category: "Nature & Wildlife",
      description: `Observe native waterfowl and tranquil reflections at a scenic waterbody near ${dest}.`,
      estimatedCost: 150,
      matchedInterests: ["nature", "wildlife"],
    },
    {
      title: `${dest} Evening Aarti & Heritage Square`,
      category: "Spiritual & Heritage",
      description: `Take in oil lamps, temple bells, and evening community life at a historic square in ${dest}.`,
      estimatedCost: 100,
      matchedInterests: ["culture", "heritage"],
    },
    {
      title: `${dest} Terraced Foothills & Village Walk`,
      category: "Cultural Walk",
      description: `Explore stone-paved village paths and scenic terraced fields on the outskirts of ${dest}.`,
      estimatedCost: 150,
      matchedInterests: ["culture", "hiking"],
    },
    {
      title: `${dest} Panoramic Watchtower & Picnic Point`,
      category: "Viewpoint",
      description: `Climb to a scenic lookout point offering 360-degree valley and mountain views in ${dest}.`,
      estimatedCost: 100,
      matchedInterests: ["scenic", "nature"],
    },
    {
      title: `${dest} Traditional Homestay Cultural Exchange`,
      category: "Community Tourism",
      description: `Connect with local hosts to learn about everyday customs, music, and hospitality in ${dest}.`,
      estimatedCost: 250,
      matchedInterests: ["culture"],
    },
  ];
  // Filter out any template titles already used in the itinerary and assign unique nearby map coordinates.
  return templates
    .filter((item) => !existingTitles.has(item.title.toLowerCase()))
    .map((item, idx) => ({
      ...item,
      coordinates: offsetCoordinatesAround(baseCoords, idx + 1),
    }));
};

// Returns clean morning, midday, and afternoon time slots matched to the number of activities scheduled on a day.
const slotsForActivityCount = (count) => {
  if (count <= 1) {
    return [{ startTime: "9:30 AM", endTime: "11:30 AM" }];
  }
  if (count === 2) {
    return [
      { startTime: "9:30 AM", endTime: "11:30 AM" },
      { startTime: "2:00 PM", endTime: "4:00 PM" },
    ];
  }
  return [
    { startTime: "9:00 AM", endTime: "10:30 AM" },
    { startTime: "11:00 AM", endTime: "12:30 PM" },
    { startTime: "2:00 PM", endTime: "3:30 PM" },
    { startTime: "3:45 PM", endTime: "5:15 PM" },
    { startTime: "5:30 PM", endTime: "6:30 PM" },
    { startTime: "6:35 PM", endTime: "7:20 PM" },
  ];
};

// Rebuilds a full chronological day schedule combining breakfast, lunch, timed sightseeing activities, and dinner.
const rebuildDayScheduleFromActivities = (activities = []) => {
  const slots = slotsForActivityCount(activities.length);

  const normalizedActivities = activities.map((act, idx) => {
    const slot = slots[idx] || { startTime: "4:00 PM", endTime: "5:30 PM" };
    return {
      ...act,
      startTime: slot.startTime,
      endTime: slot.endTime,
    };
  });

  // Shift dinner 30 minutes later if afternoon activities run past 7:00 PM.
  const lastEndMinutes =
    normalizedActivities.length > 0
      ? parseScheduleTimeToMinutes(normalizedActivities[normalizedActivities.length - 1].endTime) ?? 0
      : 0;
  const dinnerStart = lastEndMinutes > 19 * 60 ? "7:30 PM" : "7:00 PM";
  const dinnerEnd = lastEndMinutes > 19 * 60 ? "8:30 PM" : "8:00 PM";

  const schedule = [
    {
      startTime: "7:30 AM",
      endTime: "8:15 AM",
      title: "Breakfast",
      description: "Have breakfast at your hotel or a nearby local cafe before starting the day.",
      kind: "meal",
    },
    {
      startTime: "12:30 PM",
      endTime: "1:30 PM",
      title: "Lunch & Midday Break",
      description: "Enjoy an authentic Nepali lunch near your midday stop.",
      kind: "meal",
    },
  ];

  normalizedActivities.forEach((act, idx) => {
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
      attractionFeeStatus: act.attractionFeeStatus || "priced",
      matchedInterests: act.matchedInterests || [],
      matchesRequestedInterest: act.matchesRequestedInterest === true,
      suggestedTime: true,
    };
    if (idx === 0) event.isPrimary = true;
    schedule.push(event);
  });

  schedule.push({
    startTime: dinnerStart,
    endTime: dinnerEnd,
    title: "Dinner",
    description: "Enjoy dinner at your hotel or try a recommended local specialty restaurant.",
    kind: "meal",
  });

  // Sort all meals and activities strictly by start time (and end time on ties).
  schedule.sort((a, b) => {
    const aMin = parseScheduleTimeToMinutes(a.startTime) ?? 0;
    const bMin = parseScheduleTimeToMinutes(b.startTime) ?? 0;
    if (aMin !== bMin) return aMin - bMin;
    const aEnd = parseScheduleTimeToMinutes(a.endTime) ?? aMin;
    const bEnd = parseScheduleTimeToMinutes(b.endTime) ?? bMin;
    return aEnd - bEnd;
  });

  return { activities: normalizedActivities, schedule };
};

const invokeSparseActivityModel = async ({ userPrompt, systemPrompt, maxOutputTokens = 1400, generateResult, generateText }) => {
  const options = {
    systemPrompt,
    temperature: 0.2,
    maxOutputTokens,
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

const normalizeUpgradeOption = (item, travelers, destination, fallbackCostPerPerson) => {
  const title = String(item?.title || `${destination} Experience Upgrade`).trim();
  const category = String(item?.category || "Experience Upgrade").trim();
  const costPerPerson = sanitizePrice(
    item?.costPerPersonNpr ?? item?.cost_per_person_npr,
    100,
    100000,
    fallbackCostPerPerson,
  );
  const totalCost = Number.isFinite(Number(item?.total_cost_npr)) && Number(item.total_cost_npr) > 0
    ? Math.round(Number(item.total_cost_npr))
    : Math.round(costPerPerson * travelers);
  const msg = String(
    item?.recommendation_text ||
      item?.message ||
      `Add ${title} (${category}) for ~NPR ${totalCost.toLocaleString("en-US")} total for ${travelers} traveler${travelers > 1 ? "s" : ""}.`,
  ).trim();
  const description = String(
    item?.description || `${category} upgrade option in ${destination}.`,
  ).trim();

  return {
    ...item,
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
  const savingsNpr = sanitizePrice(item?.savingsNpr ?? item?.savings_npr, 0, 100000, fallbackSavings);
  const costPerPerson = sanitizePrice(item?.costPerPersonNpr ?? item?.cost_per_person_npr, 0, 100000, 500);
  const totalCost = Number.isFinite(Number(item?.total_cost_npr)) && Number(item.total_cost_npr) >= 0
    ? Math.round(Number(item.total_cost_npr))
    : Math.round(costPerPerson * travelers);
  const msg = String(
    item?.recommendation_text ||
      item?.message ||
      `Save ~NPR ${savingsNpr.toLocaleString("en-US")} by choosing ${title} (${category}).`,
  ).trim();
  const description = String(
    item?.description || `Budget-friendly ${category.toLowerCase()} option in ${destination}.`,
  ).trim();

  return {
    ...item,
    title,
    category,
    savings_npr: savingsNpr,
    cost_per_person_npr: costPerPerson,
    total_cost_npr: totalCost,
    message: msg,
    recommendation_text: msg,
    description,
  };
};

const BUDGET_FIT_FLOORS = {
  hotelPerRoomPerNight: 800,
  foodPerPersonPerDay: 600,
  localTransportPerPersonPerDay: 100,
  miscPerPersonPerDay: 0,
  activityShareOfOriginal: 0.5,
};

const runPricingPass = async (
  tripDoc,
  payload = {},
  { generateText, generateResult } = {},
  { priceScale = 1, cachedSparseActivities } = {},
) => {
  const scaled = (value, floor) => {
    if (!(priceScale < 1)) return value;
    const lowest = Math.min(value, floor);
    return Math.max(lowest, Math.round(value * priceScale));
  };

  const days = Array.isArray(tripDoc.days) ? tripDoc.days : [];
  const transport =
    tripDoc.transportation ||
    tripDoc.aiResult?.transportation ||
    tripDoc.aiResult?.final_itinerary?.transportation ||
    {};
  const accommodation =
    tripDoc.accommodation ||
    tripDoc.aiResult?.accommodation ||
    tripDoc.aiResult?.final_itinerary?.accommodation ||
    {};

  const origin = String(payload.origin || tripDoc.preferences?.origin || transport.origin || "Kathmandu").trim();
  const destination = String(tripDoc.destination || payload.destination || "Pokhara").trim();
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
    }
    if (acts.length < 3) {
      sparseDays.push({
        day: day.day,
        neededCount: 3 - acts.length,
        currentActivities: acts.map((a) => a.title),
      });
    }
  }

  let llmExtraActivities = cachedSparseActivities;
  if (llmExtraActivities === undefined) {
    llmExtraActivities = null;
    if (sparseDays.length > 0) {
      try {
        const response = await invokeSparseActivityModel({
          systemPrompt:
            "You are a Nepal travel guide. Return ONLY valid JSON with real sightseeing stops in or near the destination to fill sparse itinerary days. Do not include prices.",
          maxOutputTokens: Math.min(3500, Math.max(900, sparseDays.length * 350)),
          userPrompt: JSON.stringify({
            destination,
            interests,
            sparseDays,
            outputSchema: {
              extraActivitiesByDay: [
                {
                  day: "number",
                  activities: [
                    {
                      title: "real attraction or activity name in or near destination",
                      category: "string",
                      description: "1-2 sentence description",
                      startTime: "e.g. 2:00 PM",
                      endTime: "e.g. 3:30 PM",
                    },
                  ],
                },
              ],
            },
          }),
          generateResult,
          generateText,
        });
        if (response?.text) {
          const parsed = parseJsonObject(response.text);
          if (Array.isArray(parsed?.extraActivitiesByDay)) {
            llmExtraActivities = parsed.extraActivitiesByDay;
          }
        }
      } catch {
        llmExtraActivities = null;
      }
    }
  }

  const rawHotelPrice = parseNprNumber(
    accommodation.price_per_night_npr ?? accommodation.actual_price_npr,
  );
  const hasVerifiedHotelPrice =
    rawHotelPrice !== null && rawHotelPrice >= 300 && rawHotelPrice <= 100000;
  const pricePerNight = hasVerifiedHotelPrice
    ? Math.round(rawHotelPrice)
    : scaled(
        fallbackHotelPricePerNight(destination, travelType),
        BUDGET_FIT_FLOORS.hotelPerRoomPerNight,
      );
  const accommodationPriceSource = hasVerifiedHotelPrice
    ? String(accommodation.price_source || "Yatra For Fun").trim()
    : "Nepal Market Fallback Estimate";
  const nightlyCost = Math.round(pricePerNight * rooms);
  const totalAccommodationCost = Math.round(nightlyCost * nights);

  const hasAccommodationObj =
    Boolean(tripDoc.accommodation && typeof tripDoc.accommodation === "object") ||
    Boolean(tripDoc.aiResult?.accommodation && typeof tripDoc.aiResult.accommodation === "object") ||
    Boolean(tripDoc.aiResult?.final_itinerary?.accommodation && typeof tripDoc.aiResult.final_itinerary.accommodation === "object");

  const rawHotelLat = Number(accommodation.latitude ?? accommodation.coordinates?.latitude);
  const rawHotelLon = Number(
    accommodation.longitude ?? accommodation.lon ?? accommodation.lng ?? accommodation.coordinates?.longitude,
  );
  const resolvedHotelLat = isValidNepalCoord(rawHotelLat, rawHotelLon)
    ? rawHotelLat
    : Number((baseCoords.latitude + 0.0014).toFixed(6));
  const resolvedHotelLon = isValidNepalCoord(rawHotelLat, rawHotelLon)
    ? rawHotelLon
    : Number((baseCoords.longitude - 0.0014).toFixed(6));

  // Save verified or fallback hotel details, GPS coordinates, and stay totals across the trip document and AI result.
  if (hasAccommodationObj) {
    const enrichedAccommodation = {
      ...accommodation,
      hotel_name: accommodation.hotel_name || accommodation.name || `${destination} Recommended Stay`,
      city: accommodation.city || destination,
      latitude: resolvedHotelLat,
      longitude: resolvedHotelLon,
      coordinates: {
        latitude: resolvedHotelLat,
        longitude: resolvedHotelLon,
      },
      rooms,
      nights,
      price_per_night_npr: pricePerNight,
      nightly_cost_npr: nightlyCost,
      total_cost_npr: totalAccommodationCost,
      price_source: accommodationPriceSource,
    };
    tripDoc.accommodation = enrichedAccommodation;
    if (tripDoc.aiResult) {
      tripDoc.aiResult.accommodation = enrichedAccommodation;
      if (tripDoc.aiResult.final_itinerary) {
        tripDoc.aiResult.final_itinerary.accommodation = enrichedAccommodation;
      }
      if (tripDoc.aiResult.budget_optimization?.accommodation) {
        tripDoc.aiResult.budget_optimization.accommodation = {
          ...tripDoc.aiResult.budget_optimization.accommodation,
          latitude: resolvedHotelLat,
          longitude: resolvedHotelLon,
          rooms,
          nights,
          price_per_night_npr: pricePerNight,
          total_cost_npr: totalAccommodationCost,
          price_source: accommodationPriceSource,
        };
      }
      if (tripDoc.aiResult.budget_optimization?.itinerary?.budget_optimization?.accommodation) {
        tripDoc.aiResult.budget_optimization.itinerary.budget_optimization.accommodation = {
          ...tripDoc.aiResult.budget_optimization.itinerary.budget_optimization.accommodation,
          latitude: resolvedHotelLat,
          longitude: resolvedHotelLon,
          rooms,
          nights,
          price_per_night_npr: pricePerNight,
          total_cost_npr: totalAccommodationCost,
          price_source: accommodationPriceSource,
        };
      }
    }
  }

  // Calculate round-trip intercity bus fares plus daily local transit costs, avoiding double-charging when origin equals destination.
  const isSamePlace = Boolean(normalizePlace(origin) && normalizePlace(origin) === normalizePlace(destination));
  const fallbackTransport = estimateFallbackTransportFare(origin, destination, fareType, isSamePlace);
  const rawTransportFare = parseNprNumber(transport.total_fare_npr ?? transport.fare_npr);
  const hasVerifiedTransportFare =
    transport.fare_available !== false &&
    rawTransportFare !== null &&
    rawTransportFare >= 20 &&
    rawTransportFare <= 50000;

  const oneWayFarePerPerson = hasVerifiedTransportFare
    ? Math.round(rawTransportFare)
    : fallbackTransport.fareNpr;

  const localPerPersonPerDay = scaled(
    fallbackLocalTransportPerDay(destination),
    BUDGET_FIT_FLOORS.localTransportPerPersonPerDay,
  );
  const roundTripIntercity = isSamePlace ? 0 : Math.round(oneWayFarePerPerson * 2 * travelers);
  const localTransitCost = Math.round(localPerPersonPerDay * travelers * totalDays);
  const totalTransportCost = Math.round(
    isSamePlace ? Math.max(localTransitCost, oneWayFarePerPerson * travelers) : roundTripIntercity + localTransitCost,
  );

  // Resolve route distance, vehicle type, price source label, and route legs for display on the frontend.
  const rawDist = Number(transport.total_distance_km);
  const distanceKm =
    Number.isFinite(rawDist) && rawDist > 0
      ? Number(rawDist.toFixed(1))
      : fallbackTransport.distanceKm;

  const transportType =
    typeof transport.transport_type === "string" && transport.transport_type.trim()
      ? transport.transport_type.trim()
      : fallbackTransport.transportType;

  const sourceType = hasVerifiedTransportFare
    ? String(transport.source_type || "dotm_official_fare").trim()
    : "nepal_market_fallback_fare";
  const isTransportEstimated = hasVerifiedTransportFare
    ? transport.estimated === true || sourceType !== "dotm_official_fare"
    : true;
  const transportPriceSource = transportSourceLabel(sourceType);

  const existingLegs = Array.isArray(transport.legs) && transport.legs.length > 0 ? transport.legs : null;
  const legs =
    hasVerifiedTransportFare && existingLegs
      ? existingLegs
      : [
          {
            origin,
            destination,
            route: `${origin} to ${destination} (${transportType.replaceAll("_", " ")})`,
            distance_km: distanceKm,
            fare_npr: oneWayFarePerPerson,
            fare_type: fareType,
            estimated: isTransportEstimated,
          },
        ];

  const locations =
    Array.isArray(transport.locations) && transport.locations.length >= 2
      ? transport.locations
      : [origin, destination];

  // Store the enriched transportation summary on both the top-level trip document and nested AI result objects.
  const enrichedTransport = {
    ...transport,
    origin,
    destination,
    locations,
    transport_type: transportType,
    source_type: sourceType,
    price_source: transportPriceSource,
    estimated: isTransportEstimated,
    fare_available: true,
    fare_type: fareType,
    total_legs: legs.length,
    total_distance_km: distanceKm,
    total_fare_npr: oneWayFarePerPerson,
    one_way_fare_per_person_npr: oneWayFarePerPerson,
    round_trip_fare_per_person_npr: isSamePlace ? oneWayFarePerPerson : oneWayFarePerPerson * 2,
    local_transport_per_person_per_day_npr: localPerPersonPerDay,
    total_trip_transport_npr: totalTransportCost,
    legs,
  };

  tripDoc.transportation = enrichedTransport;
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
          price_source: transportPriceSource,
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

  // Fill in extra local stops on any day that has fewer than 3 activities so every day feels complete.
  let globalEnrichedIndex = 0;
  if (sparseDays.length > 0) {
    const llmExtraByDay = new Map(
      (Array.isArray(llmExtraActivities) ? llmExtraActivities : []).map(
        (entry) => [Number(entry.day), Array.isArray(entry.activities) ? entry.activities : []],
      ),
    );
    const fallbackPool = buildFallbackActivitiesForDestination(destination, existingTitles, baseCoords);

    for (const day of days) {
      if (!Array.isArray(day.activities)) day.activities = [];
      const needed = Math.max(0, 3 - day.activities.length);
      if (needed === 0) continue;

      const dayAnchorAct = day.activities.find(
        (a) => isValidNepalCoord(Number(a?.coordinates?.latitude), Number(a?.coordinates?.longitude)),
      );
      const dayAnchor = dayAnchorAct
        ? {
            latitude: Number(dayAnchorAct.coordinates.latitude),
            longitude: Number(dayAnchorAct.coordinates.longitude),
          }
        : baseCoords;

      const llmCandidates = llmExtraByDay.get(Number(day.day)) || [];
      for (let i = 0; i < needed; i += 1) {
        globalEnrichedIndex += 1;
        const llmAct = llmCandidates[i];
        const fbAct = fallbackPool.find((item) => !existingTitles.has(item.title.toLowerCase())) || null;

        let chosenTitle =
          llmAct?.title && !existingTitles.has(String(llmAct.title).toLowerCase())
            ? String(llmAct.title).trim()
            : fbAct?.title || `${destination} Scenic & Cultural Stop (Day ${day.day}, Stop ${i + 1})`;
        if (existingTitles.has(chosenTitle.toLowerCase())) {
          chosenTitle = `${chosenTitle} — Day ${day.day}`;
        }
        existingTitles.add(chosenTitle.toLowerCase());

        const chosenCategory = String(llmAct?.category || fbAct?.category || "Local Experience").trim();
        const chosenCost = estimateCategoryCostNpr(chosenTitle, chosenCategory);
        const attractionId = `AI_ENRICHED_D${day.day}_${i + 1}`;
        const uniqueCoords = offsetCoordinatesAround(dayAnchor, globalEnrichedIndex + Number(day.day || 1) * 3);

        day.activities.push({
          startTime: llmAct?.startTime || "2:00 PM",
          endTime: llmAct?.endTime || "3:30 PM",
          title: chosenTitle,
          description:
            llmAct?.description ||
            fbAct?.description ||
            `Explore ${chosenTitle}, a popular ${chosenCategory.toLowerCase()} highlight in ${destination}.`,
          location: `${chosenTitle}, ${destination}`,
          attractionId,
          category: chosenCategory,
          coordinates: uniqueCoords,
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
    }
  }

  // Ensure every activity has valid Nepal GPS coordinates for the map and rebuild the day's timeline including meals.
  for (let dIdx = 0; dIdx < days.length; dIdx += 1) {
    const day = days[dIdx];
    if (!Array.isArray(day.activities)) day.activities = [];
    for (let aIdx = 0; aIdx < day.activities.length; aIdx += 1) {
      const act = day.activities[aIdx];
      const lat = Number(act?.coordinates?.latitude ?? act?.latitude);
      const lon = Number(act?.coordinates?.longitude ?? act?.longitude);
      if (!isValidNepalCoord(lat, lon)) {
        act.coordinates = offsetCoordinatesAround(baseCoords, (dIdx + 1) * 7 + aIdx + 1);
      } else {
        act.coordinates = { latitude: lat, longitude: lon };
      }
    }
    const rebuilt = rebuildDayScheduleFromActivities(day.activities);
    day.activities = rebuilt.activities;
    day.schedule = rebuilt.schedule;
  }

  // Guarantee every scheduled activity has an NPR entry fee (from dataset or category estimate) and sync it to schedule items.
  const resolvedCostByActId = new Map();
  const resolvedCostByActTitle = new Map();

  for (const day of days) {
    for (const act of day.activities || []) {
      const existingCost = parseNprNumber(act.estimatedCost ?? act.estimated_cost_npr ?? act.entry_fee_npr);
      const hasValidDatasetCost =
        existingCost !== null &&
        existingCost >= 0 &&
        existingCost <= 25000 &&
        act.attractionFeeStatus !== "unknown";
      const resolvedCost = hasValidDatasetCost
        ? Math.round(existingCost)
        : estimateCategoryCostNpr(act.title, act.category);

      act.estimatedCost = resolvedCost;
      act.attractionFeeStatus = "priced";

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

  // Copy resolved entry fees back into the nested AI itinerary items and candidate recommendations.
  if (Array.isArray(tripDoc.aiResult?.final_itinerary?.days)) {
    for (const aiDay of tripDoc.aiResult.final_itinerary.days) {
      for (const item of aiDay?.items || []) {
        const idKey = String(item.attraction_id ?? item.id ?? "").trim().toLowerCase();
        const titleKey = normalizeKey(item.attraction_name || item.title || "");
        const matchedCost =
          resolvedCostByActId.get(idKey) ??
          resolvedCostByActTitle.get(titleKey) ??
          estimateCategoryCostNpr(item.attraction_name, item.category);
        item.estimated_cost_npr = matchedCost;
        item.entry_fee_npr = matchedCost;
        item.price_source = item.price_source || "smarttrip_activity_cost_dataset";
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
        estimateCategoryCostNpr(rec.attraction_name || rec.name, rec.category);
      rec.estimated_cost_npr = matchedCost;
      rec.entry_fee_npr = matchedCost;
      rec.price_source = rec.price_source || "smarttrip_activity_cost_dataset";
    }
  }

  // Add up per-person attraction entry fees across all days and multiply by the group size.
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

  // Price local food and restaurant recommendations with realistic NPR price ranges.
  const rawRestaurants =
    Array.isArray(tripDoc.restaurants) && tripDoc.restaurants.length
      ? tripDoc.restaurants
      : Array.isArray(tripDoc.aiResult?.local_foods) && tripDoc.aiResult.local_foods.length
        ? tripDoc.aiResult.local_foods
        : Array.isArray(tripDoc.aiResult?.final_itinerary?.local_foods)
          ? tripDoc.aiResult.final_itinerary.local_foods
          : [];

  const updateDishList = (list) =>
    list.map((food) => {
      const existingDishCost = parseNprNumber(food.estimated_cost_npr ?? food.average_cost_npr);
      const fbDish = fallbackDishCosts(food);
      const hasValidDishCost =
        existingDishCost !== null && existingDishCost >= 50 && existingDishCost <= 5000;
      const mid = hasValidDishCost ? Math.round(existingDishCost) : fbDish.avg;
      const low = hasValidDishCost ? Math.max(50, Math.round(mid * 0.75)) : fbDish.min;
      const high = hasValidDishCost ? Math.round(mid * 1.25) : fbDish.max;
      return {
        ...food,
        estimated_cost_npr: mid,
        priceRange: `NPR ${low} - ${high}`,
        price_source: hasValidDishCost ? "SmartTrip Food Dataset" : "Nepal Market Estimate",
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

  // Combine hotel, food, transport, attractions, and miscellaneous daily costs into the final trip budget breakdown.
  const foodPerPersonPerDay = scaled(
    fallbackFoodPerPersonPerDay(destination, travelType),
    BUDGET_FIT_FLOORS.foodPerPersonPerDay,
  );
  const totalFoodCost = Math.round(foodPerPersonPerDay * travelers * totalDays);

  const miscPerPersonPerDay = scaled(300, BUDGET_FIT_FLOORS.miscPerPersonPerDay);
  const totalMiscCost = Math.round(miscPerPersonPerDay * travelers * totalDays);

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

  // Compare total estimated trip cost against the user's requested budget and sync all nested budget fields.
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

  // Build plain-English budget status messages, optional upgrade suggestions, and money-saving tips for travelers.
  const withinBudget = requestedBudget > 0 ? componentsTotal <= requestedBudget : true;
  const biStatus = withinBudget ? "within_budget" : "slightly_over_budget";
  const biSummary =
    requestedBudget > 0
      ? withinBudget
        ? `Your estimated trip cost (NPR ${componentsTotal.toLocaleString("en-US")}) is within your NPR ${Math.round(requestedBudget).toLocaleString("en-US")} budget with NPR ${remainingVsRequested.toLocaleString("en-US")} remaining.`
        : `Your estimated trip cost (NPR ${componentsTotal.toLocaleString("en-US")}) is NPR ${overRequested.toLocaleString("en-US")} above your requested NPR ${Math.round(requestedBudget).toLocaleString("en-US")} budget; see cheaper alternatives below.`
      : `Your estimated total trip cost is NPR ${componentsTotal.toLocaleString("en-US")} for ${totalDays} day(s) and ${travelers} traveler(s).`;

  const existingBudgetRecs =
    tripDoc.budgetRecommendations ||
    tripDoc.aiResult?.budget_recommendations ||
    tripDoc.aiResult?.final_itinerary?.budget_recommendations ||
    {};

  const rawUpgrades = Array.isArray(existingBudgetRecs.upgrade_options)
    ? existingBudgetRecs.upgrade_options
    : [];
  const rawSavers = Array.isArray(existingBudgetRecs.cheaper_alternatives)
    ? existingBudgetRecs.cheaper_alternatives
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
          description: `Upgraded comfort and amenities on top of your NPR ${totalAccommodationCost.toLocaleString("en-US")} stay.`,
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
          message: `Save ~NPR ${staySave.toLocaleString("en-US")} by choosing a clean standard guesthouse or homestay.`,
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

  // Save final budget recommendations and data source labels onto the trip document.
  const enrichedBudgetRecommendations = {
    status: biStatus,
    within_budget: withinBudget,
    summary: biSummary,
    requested_budget_npr: requestedBudget > 0 ? Math.round(requestedBudget) : componentsTotal,
    estimated_total_npr: componentsTotal,
    allocated_total_npr: componentsTotal,
    remaining_budget_npr: remainingVsRequested,
    price_source: `${accommodationPriceSource} + ${transportPriceSource}`,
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

  // Record where hotel, transport, food, and attraction prices came from so the UI can display transparent attribution.
  if (tripDoc.aiResult) {
    const existingSources =
      tripDoc.aiResult.sources && typeof tripDoc.aiResult.sources === "object"
        ? tripDoc.aiResult.sources
        : {};
    tripDoc.aiResult.sources = {
      ...existingSources,
      activities: existingSources.activities || "smarttrip_recommendation_dataset",
      local_foods: existingSources.local_foods || "smarttrip_food_dataset",
      accommodation: accommodationPriceSource,
      transportation: transportPriceSource,
    };

    if (tripDoc.aiResult.price_sources && typeof tripDoc.aiResult.price_sources === "object") {
      tripDoc.aiResult.price_sources = {
        ...tripDoc.aiResult.price_sources,
        accommodation: accommodationPriceSource,
        transport: transportPriceSource,
        food_estimate: "SmartTrip Food Dataset",
        attraction_fees: "SmartTrip Activity Cost Dataset",
        miscellaneous_estimate: "Standard Daily Allowance",
        attraction_fee_status: "complete",
        unpriced_attraction_ids: [],
      };
    }

    if (tripDoc.aiResult.budget_optimization) {
      tripDoc.aiResult.budget_optimization.price_sources = {
        ...(tripDoc.aiResult.budget_optimization.price_sources || {}),
        accommodation: accommodationPriceSource,
        transport: transportPriceSource,
        food_estimate: "SmartTrip Food Dataset",
        attraction_fees: "SmartTrip Activity Cost Dataset",
        miscellaneous_estimate: "Standard Daily Allowance",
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

  return {
    tripDoc,
    cachedSparseActivities: llmExtraActivities,
    total: componentsTotal,
    fixedTotal: Math.round((hasVerifiedHotelPrice ? totalAccommodationCost : 0) + roundTripIntercity + totalAttractionsCost),
    requestedBudget,
    totalDays,
    travelers,
  };
};

const replaceContents = (target, source) => {
  for (const key of Object.keys(target)) {
    if (!Object.hasOwn(source, key)) delete target[key];
  }
  Object.assign(target, source);
};

export const enrichTripWithAiModels = async (tripDoc, payload = {}, deps = {}) => {
  if (!tripDoc || typeof tripDoc !== "object") return tripDoc;

  const pristine = structuredClone(tripDoc);
  let pass = await runPricingPass(tripDoc, payload, deps);
  const cap = maxAllowedBudget(pass.requestedBudget);
  if (!cap || pass.total <= cap) return tripDoc;

  const target = pass.fixedTotal < pass.requestedBudget ? pass.requestedBudget : cap;
  let priceScale = 1;
  for (let attempt = 0; attempt < 6 && pass.total > cap; attempt += 1) {
    const flexibleTotal = pass.total - pass.fixedTotal;
    if (flexibleTotal <= 0 || pass.fixedTotal >= target) break;
    const ratio = (target - pass.fixedTotal) / flexibleTotal;
    if (!(ratio > 0) || ratio >= 1) break;
    const nextScale = priceScale * ratio;
    if (nextScale >= priceScale - 1e-6) break;
    priceScale = nextScale;
    const fresh = structuredClone(pristine);
    pass = await runPricingPass(fresh, payload, deps, {
      priceScale,
      cachedSparseActivities: pass.cachedSparseActivities,
    });
    replaceContents(tripDoc, fresh);
  }

  if (pass.total > cap) {
    throw budgetTooLowError(pass.requestedBudget, pass.totalDays, pass.travelers);
  }
  if (process.env.NODE_ENV !== "production") {
    console.info(`[pricing] fitted trip to budget cap: total=${pass.total}, cap=${cap}, scale=${priceScale.toFixed(3)}`);
  }
  return tripDoc;
};
