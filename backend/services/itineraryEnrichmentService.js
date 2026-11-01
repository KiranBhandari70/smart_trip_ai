import { generateAssistantText } from "./llmService.js";

const parseJsonObject = (text) => {
  if (!text) return null;
  const cleaned = String(text)
    .trim()
    .replace(/^```(?:json)?/i, "")
    .replace(/```$/i, "")
    .trim();
  try {
    return JSON.parse(cleaned);
  } catch {
    const match = cleaned.match(/\{[\s\S]*\}/);
    if (!match) return null;
    try {
      return JSON.parse(match[0]);
    } catch {
      return null;
    }
  }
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

const estimateFallbackTransportFare = (origin = "", destination = "", fareType = "normal") => {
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
    schedule.push({
      startTime: act.startTime,
      endTime: act.endTime,
      title: act.title,
      description: act.description,
      kind: "activity",
      attractionId: act.attractionId,
      category: act.category,
      estimatedCost: act.estimatedCost,
      attractionFeeStatus: "priced",
      matchedInterests: act.matchedInterests || [],
      matchesRequestedInterest: act.matchesRequestedInterest === true,
    });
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

export const enrichTripWithAiModels = async (
  tripDoc,
  payload = {},
  { generateText = generateAssistantText } = {},
) => {
  if (!tripDoc || typeof tripDoc !== "object") return tripDoc;

  const origin = String(payload.origin || tripDoc.preferences?.origin || "Kathmandu").trim();
  const destination = String(tripDoc.destination || payload.destination || "Pokhara").trim();
  const travelers = Math.max(1, Number(payload.travelers || tripDoc.preferences?.travelers || 1));
  const fareType = String(payload.fare_type || tripDoc.preferences?.fare_type || "normal");
  const interests = Array.isArray(payload.interests) ? payload.interests : [];
  const days = Array.isArray(tripDoc.days) ? tripDoc.days : [];

  const transport =
    tripDoc.aiResult?.transportation ||
    tripDoc.aiResult?.final_itinerary?.transportation ||
    {};
  const needsTransportFare =
    !Number.isFinite(Number(transport.total_fare_npr)) ||
    Number(transport.total_fare_npr) <= 0 ||
    transport.fare_available === false;

  const unpricedActivities = [];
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
      if (
        !Number.isFinite(Number(act.estimatedCost)) ||
        Number(act.estimatedCost) <= 0 ||
        act.attractionFeeStatus === "unknown"
      ) {
        unpricedActivities.push({
          attractionId: String(act.attractionId || act.title),
          title: act.title,
          category: act.category || "Sightseeing",
        });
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

  let llmEnrichment = null;
  if (needsTransportFare || unpricedActivities.length > 0 || sparseDays.length > 0) {
    try {
      const prompt = JSON.stringify({
        task: "Fill missing Nepal travel fares, attraction entry/activity costs in NPR, and extra destination activities for sparse itinerary days.",
        origin,
        destination,
        fareType,
        interests,
        needsTransportFare,
        unpricedActivities,
        sparseDays,
        outputSchema: {
          transport: {
            total_fare_npr: "positive number (per person one-way NPR fare in Nepal)",
            total_distance_km: "positive number (approximate road km)",
            transport_type: "string (e.g. tourist_bus, deluxe_bus, jeep, local_transit)",
            route_summary: "string",
          },
          activityPrices: [
            {
              attractionId: "string",
              title: "string",
              estimatedCostNpr: "positive number in NPR per person (min 100)",
              description: "engaging 1-2 sentence travel description",
            },
          ],
          extraActivitiesByDay: [
            {
              day: "number",
              activities: [
                {
                  title: "real attraction or activity name in or near destination",
                  category: "string",
                  description: "1-2 sentence description",
                  estimatedCostNpr: "positive number in NPR per person (min 100)",
                  startTime: "e.g. 2:00 PM",
                  endTime: "e.g. 3:30 PM",
                },
              ],
            },
          ],
        },
      });

      const response = await generateText({
        systemPrompt:
          "You are a Nepal travel & pricing expert for Smart Trip AI. Return ONLY valid JSON matching outputSchema. Never leave any NPR fare or cost null, 0, or empty; always provide realistic Nepal NPR amounts.",
        userPrompt: prompt,
        temperature: 0.2,
        maxOutputTokens: 1200,
        json: true,
      });

      if (response?.text) {
        llmEnrichment = parseJsonObject(response.text);
      }
    } catch {
      llmEnrichment = null;
    }
  }

  // 1. Enrich Transportation Fare if missing
  if (needsTransportFare) {
    const llmTransport = llmEnrichment?.transport || {};
    const fallbackTransport = estimateFallbackTransportFare(origin, destination, fareType);
    const farePerPerson =
      Number.isFinite(Number(llmTransport.total_fare_npr)) && Number(llmTransport.total_fare_npr) > 0
        ? Math.round(Number(llmTransport.total_fare_npr))
        : fallbackTransport.fareNpr;
    const distanceKm =
      Number.isFinite(Number(llmTransport.total_distance_km)) && Number(llmTransport.total_distance_km) > 0
        ? Number(Number(llmTransport.total_distance_km).toFixed(1))
        : fallbackTransport.distanceKm;
    const transportType =
      typeof llmTransport.transport_type === "string" && llmTransport.transport_type.trim()
        ? llmTransport.transport_type.trim()
        : fallbackTransport.transportType;
    const sourceType = llmEnrichment?.transport ? "ai_model_estimated_fare" : "dataset_based_estimate";

    const enrichedTransport = {
      ...transport,
      origin,
      destination,
      locations: [origin, destination],
      transport_type: transportType,
      source_type: sourceType,
      estimated: true,
      fare_available: true,
      fare_type: fareType,
      total_legs: 1,
      total_distance_km: distanceKm,
      total_fare_npr: farePerPerson,
      legs: [
        {
          origin,
          destination,
          route: llmTransport.route_summary || `${origin} to ${destination} (${transportType.replaceAll("_", " ")})`,
          distance_km: distanceKm,
          fare_npr: farePerPerson,
          fare_type: fareType,
          estimated: true,
        },
      ],
    };

    if (tripDoc.aiResult) {
      tripDoc.aiResult.transportation = enrichedTransport;
      if (tripDoc.aiResult.final_itinerary) {
        tripDoc.aiResult.final_itinerary.transportation = enrichedTransport;
      }
      if (tripDoc.aiResult.sources) {
        tripDoc.aiResult.sources.transportation = sourceType;
      }
    }
    const totalTransportCost = farePerPerson * travelers;
    if (tripDoc.budgetBreakdown) {
      tripDoc.budgetBreakdown.transport = totalTransportCost;
    }
    if (tripDoc.budgetAllocation) {
      tripDoc.budgetAllocation.transport = totalTransportCost;
    }
  }

  // 2. Enrich Sparse Days with Additional Destination Activities
  if (sparseDays.length > 0) {
    const llmExtraByDay = new Map(
      (Array.isArray(llmEnrichment?.extraActivitiesByDay) ? llmEnrichment.extraActivitiesByDay : []).map(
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
        const chosenCost =
          Number.isFinite(Number(llmAct?.estimatedCostNpr)) && Number(llmAct.estimatedCostNpr) > 0
            ? Math.round(Number(llmAct.estimatedCostNpr))
            : fbAct?.estimatedCost || estimateCategoryCostNpr(chosenTitle, chosenCategory);

        const defaultSlots = [
          { startTime: "9:00 AM", endTime: "10:30 AM" },
          { startTime: "11:00 AM", endTime: "12:30 PM" },
          { startTime: "2:00 PM", endTime: "3:30 PM" },
          { startTime: "4:00 PM", endTime: "5:30 PM" },
        ];
        const slot = defaultSlots[day.activities.length] || { startTime: "4:00 PM", endTime: "5:30 PM" };

        day.activities.push({
          startTime: llmAct?.startTime || slot.startTime,
          endTime: llmAct?.endTime || slot.endTime,
          title: chosenTitle,
          description:
            llmAct?.description ||
            fbAct?.description ||
            `Explore ${chosenTitle}, a popular ${chosenCategory.toLowerCase()} highlight in ${destination}.`,
          location: `${chosenTitle}, ${destination}`,
          attractionId: `AI_ENRICHED_D${day.day}_${i + 1}`,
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

  // 3. Price any remaining unpriced activities across all days
  const llmPriceById = new Map();
  const llmPriceByTitle = new Map();
  for (const item of Array.isArray(llmEnrichment?.activityPrices) ? llmEnrichment.activityPrices : []) {
    const cost = Number(item?.estimatedCostNpr);
    if (Number.isFinite(cost) && cost > 0) {
      if (item.attractionId) llmPriceById.set(String(item.attractionId), item);
      if (item.title) llmPriceByTitle.set(String(item.title).toLowerCase(), item);
    }
  }

  for (const day of days) {
    for (const act of day.activities || []) {
      const hasValidCost = Number.isFinite(Number(act.estimatedCost)) && Number(act.estimatedCost) > 0;
      if (!hasValidCost || act.attractionFeeStatus === "unknown") {
        const matchedLlm =
          llmPriceById.get(String(act.attractionId)) ||
          llmPriceByTitle.get(String(act.title || "").toLowerCase());
        const resolvedCost =
          matchedLlm && Number.isFinite(Number(matchedLlm.estimatedCostNpr)) && Number(matchedLlm.estimatedCostNpr) > 0
            ? Math.round(Number(matchedLlm.estimatedCostNpr))
            : estimateCategoryCostNpr(act.title, act.category);
        act.estimatedCost = resolvedCost;
        act.attractionFeeStatus = "priced";
        if (matchedLlm?.description && (!act.description || act.description.includes("trained destination catalog"))) {
          act.description = matchedLlm.description;
        }
      } else {
        act.estimatedCost = Math.round(Number(act.estimatedCost));
        act.attractionFeeStatus = "priced";
      }
    }

    if (Array.isArray(day.schedule)) {
      const actById = new Map((day.activities || []).map((a) => [String(a.attractionId), a]));
      const actByTitle = new Map((day.activities || []).map((a) => [String(a.title || "").toLowerCase(), a]));
      for (const event of day.schedule) {
        if (event.kind === "activity") {
          const linked =
            actById.get(String(event.attractionId)) ||
            actByTitle.get(String(event.title || "").toLowerCase());
          if (linked) {
            event.estimatedCost = linked.estimatedCost;
            event.attractionFeeStatus = "priced";
          }
        }
      }
    }
  }

  // 4. Recalculate total attractions budget and summary
  const totalAttractionsCostPerPerson = days.reduce(
    (sum, day) =>
      sum +
      (day.activities || []).reduce(
        (daySum, act) => daySum + (Number.isFinite(Number(act.estimatedCost)) ? Number(act.estimatedCost) : 150),
        0,
      ),
    0,
  );
  const totalAttractionsBudget = Math.round(totalAttractionsCostPerPerson * travelers);

  if (tripDoc.budgetBreakdown) {
    tripDoc.budgetBreakdown.attractions = totalAttractionsBudget;
    tripDoc.budgetBreakdown.attractions_cost_status = "complete";
    tripDoc.budgetBreakdown.unpriced_attraction_ids = [];
    const componentsTotal =
      Number(tripDoc.budgetBreakdown.accommodation || 0) +
      Number(tripDoc.budgetBreakdown.food || 0) +
      Number(tripDoc.budgetBreakdown.transport || 0) +
      Number(tripDoc.budgetBreakdown.attractions || 0) +
      Number(tripDoc.budgetBreakdown.miscellaneous || 0);
    tripDoc.budgetBreakdown.total = Math.round(componentsTotal);
    tripDoc.estimatedBudget = tripDoc.budgetBreakdown.total;
  }

  if (tripDoc.budgetAllocation) {
    if (!Number(tripDoc.budgetAllocation.attractions) || Number(tripDoc.budgetAllocation.attractions) <= 0) {
      tripDoc.budgetAllocation.attractions = totalAttractionsBudget;
      const allocTotal =
        Number(tripDoc.budgetAllocation.accommodation || 0) +
        Number(tripDoc.budgetAllocation.food || 0) +
        Number(tripDoc.budgetAllocation.transport || 0) +
        Number(tripDoc.budgetAllocation.attractions || 0) +
        Number(tripDoc.budgetAllocation.miscellaneous || 0);
      tripDoc.budgetAllocation.total = Math.round(allocTotal);
    }
  }

  if (tripDoc.aiResult?.budget_optimization?.price_sources) {
    tripDoc.aiResult.budget_optimization.price_sources.attraction_fee_status = "complete";
    tripDoc.aiResult.budget_optimization.price_sources.unpriced_attraction_ids = [];
    tripDoc.aiResult.budget_optimization.price_sources.attraction_fees =
      llmEnrichment?.activityPrices?.length
        ? "Dataset + AI model enriched attraction & activity fees (NPR)."
        : "Dataset-matched & category-estimated attraction fees (NPR).";
  }

  const totalScheduled = days.reduce((sum, d) => sum + (d.activities?.length || 0), 0);
  tripDoc.summary = `${tripDoc.totalDays || days.length} day itinerary with ${totalScheduled} scheduled attractions in ${destination}.`;

  return tripDoc;
};
