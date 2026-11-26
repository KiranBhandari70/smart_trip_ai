import test from "node:test";
import assert from "node:assert/strict";
import { config } from "../config/env.js";
import {
  extractValidJsonString,
  generateAssistantResult,
  generateAssistantText,
  stripThinkingTags,
} from "../services/llmService.js";
import { enrichTripWithAiModels } from "../services/itineraryEnrichmentService.js";
import { createTripGenerationService, mapAiResultToTrip } from "../services/tripGenerationService.js";
import { buildFallbackItineraryMessage } from "../services/itineraryNarrativeService.js";

const buildCorruptDatasetTrip = ({ origin = "Kathmandu", destination = "Pokhara", budget = 30000 } = {}) => {
  const aiResult = {
    input: { origin, destination, number_of_days: 2, travelers: 2, budget_npr: budget },
    accommodation: {
      hotel_id: "H1",
      hotel_name: "Hotel Fewa Heritage",
      hotel_url: "https://yatraforfun.com/hotels/pokhara/fewa",
      image_urls: ["https://example.com/hotel.jpg"],
      city: destination,
      room_id: "R1",
      room_name: "Deluxe Twin Room",
      bed_type: "2 Single Beds",
      view: "Lake view",
      capacity_per_room: 2,
      rooms: 1,
      nights: 1,
      price_per_night_npr: 37891,
      nightly_cost_npr: 37891,
      total_cost_npr: 37891,
      price_source: "Yatra For Fun",
      amenities: ["Free Wi-Fi", "Breakfast", "Hot water"],
    },
    transportation: {
      origin,
      destination,
      locations: [origin, destination],
      transport_type: "bus",
      source_type: "dotm_official_fare",
      fare_type: "normal",
      fare_available: true,
      total_legs: 2,
      total_distance_km: 200,
      total_fare_npr: 99991,
      legs: [
        { origin, destination: "Mugling", route: `${origin}-Mugling`, distance_km: 110, fare_npr: 55000 },
        { origin: "Mugling", destination, route: `Mugling-${destination}`, distance_km: 90, fare_npr: 44991 },
      ],
    },
    local_foods: [
      {
        food_id: "FOOD001",
        name: "Thakali Khana Set",
        food_name: "Thakali Khana Set",
        cuisine: "Nepali (Lunch / Dinner)",
        food_type: "Set Meal",
        meal_type: "Lunch / Dinner",
        experience_type: "Restaurant",
        location: `${destination} (Restaurant)`,
        estimated_cost_npr: 99992,
        priceRange: "NPR 88881 - 99992",
      },
      {
        food_id: "FOOD002",
        name: "Momo",
        food_name: "Momo",
        cuisine: "Dumplings (Snack)",
        food_type: "Dumplings",
        meal_type: "Snack",
        experience_type: "Street Food",
        location: `${destination} (Street Food)`,
        estimated_cost_npr: 84321,
        priceRange: "NPR 70000 - 84321",
      },
    ],
    activities: {
      recommendations: [
        {
          attraction_id: "ATT1",
          attraction_name: "Phewa Lake Boating",
          category: "Water / Leisure",
          description: "Boating on Phewa Lake.",
          latitude: 28.2096,
          longitude: 83.9596,
          visit_duration_hours: 2,
          estimated_cost_npr: 1,
          entry_fee_npr: 1,
          matched_interests: ["nature"],
          score: 0.92,
        },
        {
          attraction_id: "ATT2",
          attraction_name: "World Peace Pagoda",
          category: "Viewpoint / Heritage",
          description: "Hilltop stupa overlooking Pokhara.",
          latitude: 28.201,
          longitude: 83.944,
          visit_duration_hours: 1.5,
          estimated_cost_npr: 2,
          entry_fee_npr: 2,
          matched_interests: ["culture"],
          score: 0.89,
        },
        {
          attraction_id: "ATT3",
          attraction_name: "International Mountain Museum",
          category: "Museum",
          description: "Museum documenting Himalayan mountaineering.",
          latitude: 28.188,
          longitude: 83.981,
          visit_duration_hours: 2,
          estimated_cost_npr: 77777,
          entry_fee_npr: 77777,
          matched_interests: ["culture"],
          score: 0.85,
        },
        {
          attraction_id: "ATT4",
          attraction_name: "Devi's Fall",
          category: "Waterfall",
          description: "Subsurface waterfall in Pokhara.",
          latitude: 28.19,
          longitude: 83.959,
          visit_duration_hours: 1,
          estimated_cost_npr: 66666,
          entry_fee_npr: 66666,
          matched_interests: ["nature"],
          score: 0.84,
        },
      ],
    },
    budget_optimization: {
      baseline_budget: {
        accommodation: 37891,
        food: 55555,
        transport: 199982,
        attractions: 288892,
        miscellaneous: 44444,
        total: 626764,
      },
      optimized_budget: {
        accommodation: 37891,
        food: 55555,
        transport: 199982,
        attractions: 288892,
        miscellaneous: 44444,
        total: 626764,
      },
      budget_flexibility: {
        requested_budget_npr: budget,
        estimated_total_npr: 626764,
        estimated_over_requested_npr: 596764,
      },
      budget_semantics: { optimized_is_actual_spending: false },
      price_sources: {
        accommodation: "Yatra For Fun",
        transport: "dotm_official_fare",
        food_estimate: "data/processed/food.csv",
        attraction_fees: "smarttrip_activity_cost_dataset",
        miscellaneous_estimate: "Configured default",
        attraction_fee_status: "unknown",
        unpriced_attraction_ids: ["ATT1"],
      },
      accommodation: {
        hotel_name: "Hotel Fewa Heritage",
        room_name: "Deluxe Twin Room",
        price_per_night_npr: 37891,
        total_cost_npr: 37891,
        price_source: "Yatra For Fun",
      },
      transportation: {
        origin,
        destination,
        fare_per_person_npr: 99991,
        total_cost_npr: 199982,
      },
    },
    budget_recommendations: {
      status: "slightly_over_budget",
      summary: "Stale dataset estimate NPR 626,764",
      upgrade_options: [{ title: "Stale Dataset Upgrade", recommendation_text: "NPR 99991" }],
      cheaper_alternatives: [{ title: "Stale Dataset Saver", recommendation_text: "Save NPR 88888" }],
    },
    final_itinerary: {
      origin,
      destination,
      duration_days: 2,
      travelers: 2,
      days: [
        {
          day: 1,
          items: [
            {
              attraction_id: "ATT1",
              attraction_name: "Phewa Lake Boating",
              category: "Water / Leisure",
              description: "Boating on Phewa Lake.",
              start_time: "9:00 AM",
              end_time: "11:00 AM",
              latitude: 28.2096,
              longitude: 83.9596,
              estimated_cost_npr: 1,
              matched_interests: ["nature"],
              score: 0.92,
            },
            {
              attraction_id: "ATT2",
              attraction_name: "World Peace Pagoda",
              category: "Viewpoint / Heritage",
              description: "Hilltop stupa overlooking Pokhara.",
              start_time: "12:00 PM",
              end_time: "1:30 PM",
              latitude: 28.201,
              longitude: 83.944,
              estimated_cost_npr: 2,
              matched_interests: ["culture"],
              score: 0.89,
            },
            {
              attraction_id: "ATT3",
              attraction_name: "International Mountain Museum",
              category: "Museum",
              description: "Museum documenting Himalayan mountaineering.",
              start_time: "3:00 PM",
              end_time: "5:00 PM",
              latitude: 28.188,
              longitude: 83.981,
              estimated_cost_npr: 77777,
              matched_interests: ["culture"],
              score: 0.85,
            },
          ],
        },
        {
          day: 2,
          items: [
            {
              attraction_id: "ATT4",
              attraction_name: "Devi's Fall",
              category: "Waterfall",
              description: "Subsurface waterfall in Pokhara.",
              start_time: "9:30 AM",
              end_time: "10:30 AM",
              latitude: 28.19,
              longitude: 83.959,
              estimated_cost_npr: 66666,
              matched_interests: ["nature"],
              score: 0.84,
            },
          ],
        },
      ],
    },
    sources: {
      accommodation: "Yatra For Fun",
      transportation: "dotm_official_fare",
      activities: "smarttrip_recommendation_dataset",
      local_foods: "smarttrip_food_dataset",
    },
  };

  aiResult.final_itinerary.accommodation = { ...aiResult.accommodation };
  aiResult.final_itinerary.transportation = { ...aiResult.transportation };
  aiResult.final_itinerary.local_foods = [...aiResult.local_foods];
  aiResult.final_itinerary.budget_recommendations = { ...aiResult.budget_recommendations };

  const payload = {
    origin,
    destination,
    season: "autumn",
    number_of_days: 2,
    travelers: 2,
    budget,
    interests: ["nature", "culture"],
    fare_type: "normal",
    user_latitude: 28.2096,
    user_longitude: 83.9856,
  };

  const tripDoc = mapAiResultToTrip(aiResult, payload, "user-42");
  return { tripDoc, payload };
};

test("stripThinkingTags and extractValidJsonString parse Qwen thinking blocks and markdown fences", () => {
  const raw = `<think>Let me calculate Pokhara prices...\n{"bad": true}\n</think>\n\`\`\`json\n{"price": 3200, "city": "Pokhara"}\n\`\`\`\nHope that helps!`;
  const stripped = stripThinkingTags(raw);
  assert.equal(stripped.includes("<think>"), false);
  const extracted = extractValidJsonString(raw);
  assert.deepEqual(JSON.parse(extracted), { price: 3200, city: "Pokhara" });

  const unclosedThink = `<think>Thinking without close tag...\n{"ok": true}`;
  assert.deepEqual(JSON.parse(extractValidJsonString(unclosedThink)), { ok: true });

  assert.equal(extractValidJsonString("Not json at all"), null);
  assert.equal(extractValidJsonString('{"broken": '), null);
});

test("llmService falls back from failing Gemini to Qwen/Groq and strips think blocks", async (t) => {
  const prevKeys = {
    geminiApiKey: config.geminiApiKey,
    qwenApiKey: config.qwenApiKey,
    groqApiKey: config.groqApiKey,
    groqModel: config.groqModel,
  };
  t.after(() => Object.assign(config, prevKeys));

  config.geminiApiKey = "test-gemini-key";
  config.qwenApiKey = "";
  config.groqApiKey = "test-groq-key";
  config.groqModel = "qwen/qwen3-32b";

  const groqCalls = [];
  const result = await generateAssistantResult(
    {
      userPrompt: "Price Pokhara hotel",
      systemPrompt: "Return valid JSON",
      json: true,
      temperature: 0.2,
    },
    {},
    {
      geminiClientFactory: () => ({
        models: {
          generateContent: async ({ model }) => {
            if (model === "gemini-2.5-flash") throw new Error("quota exceeded");
            return { text: "not-valid-json" };
          },
        },
      }),
      httpPost: async (url, body) => {
        groqCalls.push({ url, model: body.model, system: body.messages[0].content });
        return {
          data: {
            choices: [
              {
                message: {
                  content: `<think>Estimating mid-range hotel in Pokhara...</think>\n{"hotel": 3500}`,
                },
              },
            ],
          },
        };
      },
    },
  );

  assert.equal(result.provider, "groq");
  assert.equal(result.model, "qwen/qwen3-32b");
  assert.deepEqual(JSON.parse(result.text), { hotel: 3500 });
  assert.equal(groqCalls[0].system, "Return valid JSON");
});

test("llmService retries Qwen on Groq without response_format if 400 occurs and preserves string signature", async (t) => {
  const prevKeys = {
    geminiApiKey: config.geminiApiKey,
    qwenApiKey: config.qwenApiKey,
    groqApiKey: config.groqApiKey,
    groqModel: config.groqModel,
  };
  t.after(() => Object.assign(config, prevKeys));

  config.geminiApiKey = "";
  config.qwenApiKey = "";
  config.groqApiKey = "test-groq-key";
  config.groqModel = "qwen/qwen3-32b";

  let attempts = 0;
  const text = await generateAssistantText(
    "Return JSON",
    { json: true },
    {
      httpPost: async (_url, body) => {
        attempts += 1;
        if (body.response_format) {
          const err = new Error("json_validate_failed");
          err.response = { status: 400 };
          throw err;
        }
        return {
          data: {
            choices: [{ message: { content: "<think>ok</think>{\"ok\":1}" } }],
          },
        };
      },
    },
  );

  assert.equal(attempts, 2);
  assert.deepEqual(JSON.parse(text), { ok: 1 });
});

test("llmService tries direct Qwen provider when qwenApiKey is configured", async (t) => {
  const prevKeys = {
    geminiApiKey: config.geminiApiKey,
    qwenApiKey: config.qwenApiKey,
    qwenModel: config.qwenModel,
    groqApiKey: config.groqApiKey,
  };
  t.after(() => Object.assign(config, prevKeys));

  config.geminiApiKey = "";
  config.qwenApiKey = "test-qwen-key";
  config.qwenModel = "qwen-plus";
  config.groqApiKey = "";

  const result = await generateAssistantResult(
    "Hello",
    { json: true },
    {
      httpPost: async (url, body) => {
        assert.match(url, /compatible-mode/);
        assert.equal(body.model, "qwen-plus");
        return {
          data: { choices: [{ message: { content: "{\"fare\": 1200}" } }] },
        };
      },
    },
  );
  assert.equal(result.provider, "qwen");
  assert.equal(result.model, "qwen-plus");
  assert.deepEqual(JSON.parse(result.text), { fare: 1200 });
});

test("enrichTripWithAiModels replaces all corrupt dataset prices with LLM prices without leaking dataset numbers", async () => {
  const { tripDoc, payload } = buildCorruptDatasetTrip({ origin: "Kathmandu", destination: "Pokhara", budget: 25000 });
  let capturedPrompt = "";

  await enrichTripWithAiModels(tripDoc, payload, {
    generateResult: async (prompt) => {
      capturedPrompt = prompt;
      return {
        provider: "gemini",
        model: "gemini-2.5-flash",
        text: JSON.stringify({
          accommodation: {
            price_per_night_npr: 3500,
            tier: "mid-range",
            pricing_note: "Lakeside mid-range twin room in autumn",
          },
          transport: {
            one_way_fare_per_person_npr: 1200,
            local_transport_per_person_per_day_npr: 400,
            total_distance_km: 200,
            transport_type: "tourist_bus",
            route_summary: "Kathmandu to Pokhara tourist bus",
          },
          food: {
            cost_per_person_per_day_npr: 1200,
            pricing_note: "3 meals per day in Pokhara",
          },
          miscellaneous: {
            cost_per_person_per_day_npr: 300,
            pricing_note: "Water and snacks",
          },
          activityPrices: [
            { attractionId: "ATT1", title: "Phewa Lake Boating", estimatedCostNpr: 600 },
            { attractionId: "ATT2", title: "World Peace Pagoda", estimatedCostNpr: 0 },
            { attractionId: "ATT3", title: "International Mountain Museum", estimatedCostNpr: 400 },
            { attractionId: "ATT4", title: "Devi's Fall", estimatedCostNpr: 100 },
          ],
          localFoodPrices: [
            { name: "Thakali Khana Set", minCostNpr: 450, maxCostNpr: 750, avgCostNpr: 600 },
            { name: "Momo", minCostNpr: 150, maxCostNpr: 280, avgCostNpr: 220 },
          ],
          extraActivitiesByDay: [
            {
              day: 2,
              activities: [
                {
                  title: "Sarangkot Viewpoint",
                  category: "Viewpoint",
                  description: "Panoramic Himalayan sunrise viewpoint above Pokhara.",
                  estimatedCostNpr: 0,
                  startTime: "11:00 AM",
                  endTime: "12:30 PM",
                },
                {
                  title: "Bindhyabasini Temple",
                  category: "Temple",
                  description: "Historic hilltop shrine in Pokhara old bazaar.",
                  estimatedCostNpr: 0,
                  startTime: "2:00 PM",
                  endTime: "3:30 PM",
                },
              ],
            },
          ],
          budgetIntelligence: {
            upgradeOptions: [
              {
                title: "Paragliding over Phewa Lake",
                category: "Adventure",
                costPerPersonNpr: 8500,
                message: "Add NPR 17,000 for tandem paragliding for 2 travelers.",
                description: "25-30 minute tandem flight from Sarangkot.",
              },
            ],
            cheaperAlternatives: [
              {
                title: "Local Microbus & Lakeside Guesthouse",
                category: "Budget Stay & Transit",
                savingsNpr: 2800,
                costPerPersonNpr: 1800,
                message: "Save NPR 2,800 with a standard guesthouse and highway microbus.",
                description: "Comfortable budget option near Lakeside.",
              },
            ],
          },
        }),
      };
    },
  });

  // Verify corrupt dataset prices were NOT sent to the LLM prompt
  for (const sentinel of ["37891", "99991", "99992", "88881", "84321", "77777", "66666", "55555", "626764"]) {
    assert.equal(capturedPrompt.includes(sentinel), false, `Prompt leaked dataset price ${sentinel}`);
  }

  // Deterministic math checks (2 days, 1 night, 1 room, 2 travelers)
  // Accommodation: 3500 * 1 room * 1 night = 3500
  // Transport: (1200 * 2 * 2) + (400 * 2 * 2) = 4800 + 1600 = 6400
  // Food: 1200 * 2 * 2 = 4800
  // Attractions: (600 + 0 + 400 + 100 + 0 + 0) * 2 = 2200
  // Miscellaneous: 300 * 2 * 2 = 1200
  // Total: 3500 + 6400 + 4800 + 2200 + 1200 = 18100
  assert.equal(tripDoc.estimatedBudget, 18100);
  assert.deepEqual(
    {
      accommodation: tripDoc.budgetBreakdown.accommodation,
      food: tripDoc.budgetBreakdown.food,
      transport: tripDoc.budgetBreakdown.transport,
      attractions: tripDoc.budgetBreakdown.attractions,
      miscellaneous: tripDoc.budgetBreakdown.miscellaneous,
      total: tripDoc.budgetBreakdown.total,
    },
    {
      accommodation: 3500,
      food: 4800,
      transport: 6400,
      attractions: 2200,
      miscellaneous: 1200,
      total: 18100,
    },
  );
  assert.deepEqual(tripDoc.budgetAllocation, {
    accommodation: 3500,
    food: 4800,
    transport: 6400,
    attractions: 2200,
    miscellaneous: 1200,
    total: 18100,
  });

  // Accommodation metadata preserved, prices replaced
  assert.equal(tripDoc.aiResult.accommodation.hotel_name, "Hotel Fewa Heritage");
  assert.equal(tripDoc.aiResult.accommodation.price_per_night_npr, 3500);
  assert.equal(tripDoc.aiResult.accommodation.total_cost_npr, 3500);
  assert.equal(tripDoc.aiResult.accommodation.price_source, "LLM Pricing (gemini: gemini-2.5-flash)");

  // Multi-leg transport fares re-allocated proportionally to 1200
  assert.equal(tripDoc.aiResult.transportation.total_fare_npr, 1200);
  assert.equal(tripDoc.aiResult.transportation.total_trip_transport_npr, 6400);
  assert.equal(tripDoc.aiResult.transportation.legs.length, 2);
  assert.equal(
    tripDoc.aiResult.transportation.legs.reduce((sum, l) => sum + l.fare_npr, 0),
    1200,
  );

  // Free (0 NPR) attractions preserved as priced, and sparse Day 2 enriched to 3 activities
  assert.equal(tripDoc.days[0].activities[0].estimatedCost, 600);
  assert.equal(tripDoc.days[0].activities[1].estimatedCost, 0);
  assert.equal(tripDoc.days[0].activities[1].attractionFeeStatus, "priced");
  assert.equal(tripDoc.days[1].activities.length, 3);
  assert.equal(tripDoc.days[1].activities[0].estimatedCost, 100);
  assert.equal(tripDoc.days[1].activities[1].estimatedCost, 0);
  assert.equal(tripDoc.days[1].activities[1].attractionFeeStatus, "priced");

  // Local foods priced
  assert.equal(tripDoc.restaurants[0].estimated_cost_npr, 600);
  assert.equal(tripDoc.restaurants[0].priceRange, "NPR 450 - 750");
  assert.equal(tripDoc.restaurants[1].estimated_cost_npr, 220);

  // Budget intelligence updated with both message and recommendation_text
  assert.equal(tripDoc.budgetRecommendations.within_budget, true);
  assert.equal(tripDoc.budgetRecommendations.estimated_total_npr, 18100);
  assert.equal(tripDoc.budgetRecommendations.remaining_budget_npr, 6900);
  assert.ok(tripDoc.budgetRecommendations.upgrade_options[0].message);
  assert.ok(tripDoc.budgetRecommendations.upgrade_options[0].recommendation_text);
  assert.ok(tripDoc.budgetRecommendations.cheaper_alternatives[0].message);
  assert.ok(tripDoc.budgetRecommendations.cheaper_alternatives[0].recommendation_text);

  // Sources updated cleanly while keeping recommendation dataset attribution
  assert.equal(tripDoc.aiResult.sources.activities, "smarttrip_recommendation_dataset");
  assert.equal(tripDoc.aiResult.sources.accommodation, "LLM Pricing (gemini: gemini-2.5-flash)");
  assert.equal(tripDoc.aiResult.sources.transportation, "LLM Pricing (gemini: gemini-2.5-flash)");
  assert.deepEqual(tripDoc.aiResult.budget_optimization.price_sources.unpriced_attraction_ids, []);

  // Narrative formatting has no double "NPR NPR"
  const narrative = buildFallbackItineraryMessage(tripDoc);
  assert.equal(/NPR\s+NPR/i.test(narrative), false);
});

test("enrichTripWithAiModels avoids doubling intercity fare for same-city trips", async () => {
  const { tripDoc, payload } = buildCorruptDatasetTrip({
    origin: "Kathmandu",
    destination: "Kathmandu",
    budget: 20000,
  });

  await enrichTripWithAiModels(tripDoc, payload, {
    generateResult: async () => ({
      provider: "groq",
      model: "qwen/qwen3-32b",
      text: JSON.stringify({
        accommodation: { price_per_night_npr: 2800 },
        transport: {
          one_way_fare_per_person_npr: 250,
          local_transport_per_person_per_day_npr: 450,
          total_distance_km: 12,
          transport_type: "local_valley_transit",
        },
        food: { cost_per_person_per_day_npr: 1000 },
        miscellaneous: { cost_per_person_per_day_npr: 200 },
        activityPrices: [
          { attractionId: "ATT1", title: "Phewa Lake Boating", estimatedCostNpr: 0 },
          { attractionId: "ATT2", title: "World Peace Pagoda", estimatedCostNpr: 100 },
          { attractionId: "ATT3", title: "International Mountain Museum", estimatedCostNpr: 200 },
          { attractionId: "ATT4", title: "Devi's Fall", estimatedCostNpr: 100 },
        ],
        localFoodPrices: [],
      }),
    }),
  });

  // Same city: localTransitCost = 450 * 2 * 2 = 1800 vs oneWay * travelers = 500 -> max = 1800 (no round-trip intercity added)
  assert.equal(tripDoc.budgetBreakdown.transport, 1800);
  assert.equal(tripDoc.aiResult.transportation.round_trip_fare_per_person_npr, 250);
});

test("enrichTripWithAiModels falls back safely when LLM fails and discards corrupt dataset prices", async () => {
  const { tripDoc, payload } = buildCorruptDatasetTrip({ origin: "Kathmandu", destination: "Pokhara", budget: 30000 });

  await enrichTripWithAiModels(tripDoc, payload, {
    generateResult: async () => {
      throw new Error("All LLM providers unavailable");
    },
  });

  assert.ok(tripDoc.estimatedBudget > 0 && tripDoc.estimatedBudget < 100000);
  assert.notEqual(tripDoc.aiResult.accommodation.price_per_night_npr, 37891);
  assert.notEqual(tripDoc.aiResult.transportation.total_fare_npr, 99991);
  assert.notEqual(tripDoc.days[0].activities[0].estimatedCost, 1);
  assert.notEqual(tripDoc.days[0].activities[1].estimatedCost, 2);
  assert.notEqual(tripDoc.restaurants[0].estimated_cost_npr, 99992);
  assert.match(tripDoc.aiResult.sources.accommodation, /Fallback/i);
  assert.equal(tripDoc.days[1].activities.length, 3);
});

test("createTripGenerationService saves LLM-priced itinerary end-to-end", async () => {
  const { tripDoc: templateDoc, payload } = buildCorruptDatasetTrip();
  const saved = [];
  const service = createTripGenerationService({
    tripModel: {
      countDocuments: async () => 0,
      create: async (doc) => {
        saved.push(doc);
        return { _id: "trip-llm-1", ...doc };
      },
    },
    aiRequest: async () => templateDoc.aiResult,
    coordinateResolver: async () => ({ latitude: 28.2096, longitude: 83.9856 }),
    schedulePlanner: async (aiRes) =>
      aiRes.final_itinerary.days.map((d) => ({
        day: d.day,
        schedule: d.items.map((item) => ({
          kind: "activity",
          attractionId: item.attraction_id,
          title: item.attraction_name,
          startTime: item.start_time,
          endTime: item.end_time,
          description: item.description,
          category: item.category,
          matchesRequestedInterest: true,
        })),
      })),
    enrichmentService: (doc, reqPayload) =>
      enrichTripWithAiModels(doc, reqPayload, {
        generateResult: async () => ({
          provider: "gemini",
          model: "gemini-2.5-flash",
          text: JSON.stringify({
            accommodation: { price_per_night_npr: 3200 },
            transport: { one_way_fare_per_person_npr: 1100, local_transport_per_person_per_day_npr: 300 },
            food: { cost_per_person_per_day_npr: 1000 },
            miscellaneous: { cost_per_person_per_day_npr: 250 },
            activityPrices: [
              { attractionId: "ATT1", title: "Phewa Lake Boating", estimatedCostNpr: 500 },
              { attractionId: "ATT2", title: "World Peace Pagoda", estimatedCostNpr: 0 },
              { attractionId: "ATT3", title: "International Mountain Museum", estimatedCostNpr: 300 },
              { attractionId: "ATT4", title: "Devi's Fall", estimatedCostNpr: 100 },
            ],
            localFoodPrices: [
              { name: "Thakali Khana Set", minCostNpr: 400, maxCostNpr: 650, avgCostNpr: 500 },
              { name: "Momo", minCostNpr: 150, maxCostNpr: 250, avgCostNpr: 200 },
            ],
          }),
        }),
      }),
  });

  const trip = await service.generateAndSave("user-1", payload);
  assert.equal(saved.length, 1);
  assert.equal(trip._id, "trip-llm-1");
  assert.equal(trip.aiResult.accommodation.price_per_night_npr, 3200);
  assert.equal(trip.aiResult.transportation.total_fare_npr, 1100);
  assert.equal(trip.budgetBreakdown.accommodation, 3200);
  assert.equal(trip.budgetBreakdown.food, 4000);
  assert.equal(trip.budgetBreakdown.transport, 5600);
});
