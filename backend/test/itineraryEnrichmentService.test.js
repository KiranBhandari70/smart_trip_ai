// Backend unit tests for multi-provider LLM fallback and AI itinerary enrichment.
// Verifies Qwen/Groq/Gemini JSON cleaning, provider failover, verified Yatra For Fun hotel
// and DoTM bus fare protection, corrupt dataset price recovery, and multi-day map pin scheduling.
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

// Helper builder that creates a 2-day mock trip containing exaggerated or corrupt dataset numbers
// so tests can prove enrichment sanitizes bad values while protecting verified real-world fares.
const buildCorruptDatasetTrip = ({ origin = "Kathmandu", destination = "Pokhara", budget = 30000 } = {}) => {
  const aiResult = {
    input: { origin, destination, number_of_days: 2, travelers: 2, budget_npr: budget },
    // Mock hotel record initially given an inflated nightly rate before individual test overrides.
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
    // Mock DoTM bus route with intentionally corrupt 99,991 NPR fare to test fare sanitization.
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
    // Mock local food entries with corrupt five-digit prices that enrichment should replace with realistic meal costs.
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
    // Mock attraction recommendations mixing tiny placeholder fees and corrupt five-digit entry fees.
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

  // Copy top-level travel components onto final_itinerary and map into a backend Trip document.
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

// Tests that Qwen reasoning <think> tags and Markdown code fences are stripped cleanly before extracting valid JSON.
test("stripThinkingTags and extractValidJsonString parse Qwen thinking blocks and markdown fences", () => {
  // Verify closed <think> blocks and fenced JSON parse accurately while inner fake JSON is ignored.
  const raw = `<think>Let me calculate Pokhara prices...\n{"bad": true}\n</think>\n\`\`\`json\n{"price": 3200, "city": "Pokhara"}\n\`\`\`\nHope that helps!`;
  const stripped = stripThinkingTags(raw);
  assert.equal(stripped.includes("<think>"), false);
  const extracted = extractValidJsonString(raw);
  assert.deepEqual(JSON.parse(extracted), { price: 3200, city: "Pokhara" });

  // Verify unclosed <think> prefixes and malformed non-JSON inputs are handled safely.
  const unclosedThink = `<think>Thinking without close tag...\n{"ok": true}`;
  assert.deepEqual(JSON.parse(extractValidJsonString(unclosedThink)), { ok: true });

  assert.equal(extractValidJsonString("Not json at all"), null);
  assert.equal(extractValidJsonString('{"broken": '), null);
});

// Tests that when Gemini fails with quota or invalid JSON errors, llmService falls back to Groq Qwen and strips <think> tags.
test("llmService falls back from failing Gemini to Qwen/Groq and strips think blocks", async (t) => {
  // Save and override environment API keys for isolated provider failover testing.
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

  // Mock Gemini to fail and Groq HTTP POST to return a <think>-prefixed JSON response.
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

  // Confirm Groq fulfilled the request and returned clean parsed JSON.
  assert.equal(result.provider, "groq");
  assert.equal(result.model, "qwen/qwen3-32b");
  assert.deepEqual(JSON.parse(result.text), { hotel: 3500 });
  assert.equal(groqCalls[0].system, "Return valid JSON");
});

// Tests that if Groq rejects strict response_format with HTTP 400, llmService retries without response_format and extracts JSON.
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

  // Fail the first HTTP call when response_format is present, then succeed on the second attempt.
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

// Tests that configuring qwenApiKey sends requests directly to DashScope's OpenAI-compatible Qwen endpoint.
test("llmService tries direct Qwen provider when qwenApiKey is configured", async (t) => {
  const prevKeys = {
    geminiApiKey: config.geminiApiKey,
    qwenApiKey: config.qwenApiKey,
    qwenModel: config.qwenModel,
    qwenBaseUrl: config.qwenBaseUrl,
    groqApiKey: config.groqApiKey,
  };
  t.after(() => Object.assign(config, prevKeys));

  config.geminiApiKey = "";
  config.qwenApiKey = "test-qwen-key";
  config.qwenModel = "qwen-plus";
  config.qwenBaseUrl = "";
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

// Tests that verified Yatra For Fun hotel rates and official DoTM bus fares are never overwritten by hallucinated LLM numbers.
test("enrichTripWithAiModels preserves verified Yatra For Fun hotel and DoTM transport prices without LLM hallucination", async () => {
  // Set up realistic verified dataset fares for hotel, bus route, local restaurants, and activity entry tickets.
  const { tripDoc, payload } = buildCorruptDatasetTrip({ origin: "Kathmandu", destination: "Pokhara", budget: 25000 });
  tripDoc.aiResult.accommodation.price_per_night_npr = 3780;
  tripDoc.aiResult.accommodation.nightly_cost_npr = 3780;
  tripDoc.aiResult.accommodation.total_cost_npr = 3780;
  tripDoc.aiResult.accommodation.address = "Lakeside, Street no 6";
  tripDoc.aiResult.transportation.total_fare_npr = 783;
  tripDoc.aiResult.transportation.legs = [
    { origin: "Kathmandu", destination: "Pokhara", route: "Kathmandu-Pokhara", distance_km: 202, fare_npr: 783, fare_type: "normal", dotm_route_id: 44 },
  ];
  tripDoc.aiResult.transportation.total_legs = 1;
  tripDoc.aiResult.transportation.total_distance_km = 202;
  tripDoc.restaurants[0].estimated_cost_npr = 550;
  tripDoc.restaurants[1].estimated_cost_npr = 200;
  tripDoc.days[0].activities[0].estimatedCost = 350;
  tripDoc.days[0].activities[0].attractionFeeStatus = "priced";
  tripDoc.days[0].activities[1].estimatedCost = 100;
  tripDoc.days[0].activities[1].attractionFeeStatus = "priced";
  tripDoc.days[0].activities[2].estimatedCost = 250;
  tripDoc.days[0].activities[2].attractionFeeStatus = "priced";
  tripDoc.days[1].activities[0].estimatedCost = 150;
  tripDoc.days[1].activities[0].attractionFeeStatus = "priced";

  // Run enrichment with a mock LLM returning inflated hotel and bus fares plus two extra day-2 activities.
  await enrichTripWithAiModels(tripDoc, payload, {
    generateResult: async () => ({
      provider: "gemini",
      model: "gemini-2.5-flash",
      text: JSON.stringify({
        accommodation: { price_per_night_npr: 9999 },
        transport: { one_way_fare_per_person_npr: 4500 },
        extraActivitiesByDay: [
          {
            day: 2,
            activities: [
              {
                title: "Sarangkot Viewpoint",
                category: "Viewpoint",
                description: "Panoramic Himalayan sunrise viewpoint above Pokhara.",
                startTime: "11:00 AM",
                endTime: "12:30 PM",
              },
              {
                title: "Bindhyabasini Temple",
                category: "Temple",
                description: "Historic hilltop shrine in Pokhara old bazaar.",
                startTime: "2:00 PM",
                endTime: "3:30 PM",
              },
            ],
          },
        ],
      }),
    }),
  });

  // Verify Yatra For Fun hotel details and DoTM bus fares stayed unchanged while day 2 gained the extra activities.
  assert.equal(tripDoc.aiResult.accommodation.hotel_name, "Hotel Fewa Heritage");
  assert.equal(tripDoc.aiResult.accommodation.address, "Lakeside, Street no 6");
  assert.equal(tripDoc.aiResult.accommodation.price_per_night_npr, 3780);
  assert.equal(tripDoc.aiResult.accommodation.total_cost_npr, 3780);
  assert.equal(tripDoc.aiResult.accommodation.price_source, "Yatra For Fun");

  assert.equal(tripDoc.aiResult.transportation.total_fare_npr, 783);
  assert.equal(tripDoc.aiResult.transportation.round_trip_fare_per_person_npr, 1566);
  assert.equal(tripDoc.aiResult.transportation.source_type, "dotm_official_fare");
  assert.equal(tripDoc.aiResult.transportation.estimated, false);
  assert.equal(tripDoc.aiResult.transportation.legs.length, 1);
  assert.equal(tripDoc.aiResult.transportation.legs[0].fare_npr, 783);

  assert.equal(tripDoc.budgetBreakdown.accommodation, 3780);
  assert.equal(tripDoc.budgetBreakdown.transport, 4332);
  assert.equal(tripDoc.budgetBreakdown.food, 4400);
  assert.equal(tripDoc.budgetBreakdown.attractions, 2100);
  assert.equal(tripDoc.budgetBreakdown.miscellaneous, 1200);
  assert.equal(tripDoc.estimatedBudget, 15812);

  assert.equal(tripDoc.days[1].activities.length, 3);

  assert.equal(tripDoc.restaurants[0].estimated_cost_npr, 550);
  assert.equal(tripDoc.restaurants[1].estimated_cost_npr, 200);

  assert.equal(tripDoc.aiResult.sources.accommodation, "Yatra For Fun");
  assert.equal(tripDoc.aiResult.sources.transportation, "DoTM Official Fare");

  const narrative = buildFallbackItineraryMessage(tripDoc);
  assert.equal(/NPR\s+NPR/i.test(narrative), false);
});

// Tests that when origin and destination are the same city, enrichment uses local daily transit allowances instead of doubling an intercity bus ticket.
test("enrichTripWithAiModels avoids doubling intercity fare for same-city trips", async () => {
  // Configure a Kathmandu-to-Kathmandu local trip with local_transit transport type.
  const { tripDoc, payload } = buildCorruptDatasetTrip({
    origin: "Kathmandu",
    destination: "Kathmandu",
    budget: 20000,
  });
  tripDoc.aiResult.accommodation.price_per_night_npr = 2800;
  tripDoc.aiResult.transportation.total_fare_npr = 50;
  tripDoc.aiResult.transportation.transport_type = "local_transit";
  tripDoc.aiResult.transportation.source_type = "dataset_based_estimate";

  // Run enrichment offline and confirm transport cost uses only local daily transit without doubling the 50 NPR fare.
  await enrichTripWithAiModels(tripDoc, payload, {
    generateResult: async () => {
      throw new Error("skip llm");
    },
  });

  assert.equal(tripDoc.budgetBreakdown.transport, 1200);
  assert.equal(tripDoc.aiResult.transportation.round_trip_fare_per_person_npr, 50);
});

// Tests that when hotel price is zero, bus fare is corrupt, and all LLMs are offline, enrichment recovers with realistic Nepal fallback prices.
test("enrichTripWithAiModels falls back safely when dataset prices are missing or corrupt", async () => {
  const { tripDoc, payload } = buildCorruptDatasetTrip({ origin: "Kathmandu", destination: "Pokhara", budget: 30000 });
  tripDoc.aiResult.accommodation.price_per_night_npr = 0;
  tripDoc.aiResult.transportation.total_fare_npr = 99991;

  // Simulate complete LLM outage so deterministic Nepal fallback pricing handles every category.
  await enrichTripWithAiModels(tripDoc, payload, {
    generateResult: async () => {
      throw new Error("All LLM providers unavailable");
    },
  });

  // Verify fallback hotel rate (3000), Kathmandu-Pokhara route fare (783), sanitized food price, and 3 day-2 activities.
  assert.ok(tripDoc.estimatedBudget > 0 && tripDoc.estimatedBudget < 100000);
  assert.equal(tripDoc.aiResult.accommodation.price_per_night_npr, 3000);
  assert.equal(tripDoc.aiResult.transportation.total_fare_npr, 783);
  assert.notEqual(tripDoc.restaurants[0].estimated_cost_npr, 99992);
  assert.match(tripDoc.aiResult.sources.accommodation, /Fallback/i);
  assert.equal(tripDoc.days[1].activities.length, 3);
});

// Tests the full createTripGenerationService workflow wired together with enrichTripWithAiModels and a mock Trip model.
test("createTripGenerationService saves dataset-priced itinerary end-to-end", async () => {
  // Prepare verified hotel and DoTM bus prices on the template AI output.
  const { tripDoc: templateDoc, payload } = buildCorruptDatasetTrip();
  templateDoc.aiResult.accommodation.price_per_night_npr = 3780;
  templateDoc.aiResult.transportation.total_fare_npr = 783;
  templateDoc.aiResult.transportation.source_type = "dotm_official_fare";
  templateDoc.aiResult.transportation.legs = [
    { origin: "Kathmandu", destination: "Pokhara", route: "Kathmandu-Pokhara", distance_km: 202, fare_npr: 783 },
  ];
  const saved = [];
  // Instantiate the trip generation service with mocked persistence, geocoding, schedule planning, and enrichment.
  const service = createTripGenerationService({
    tripModel: {
      countDocuments: async () => 0,
      create: async (doc) => {
        saved.push(doc);
        return { _id: "trip-dataset-1", ...doc };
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
        generateResult: async () => {
          throw new Error("no llm needed for pricing");
        },
      }),
  });

  // Generate and save the trip, then assert verified accommodation and transport totals were persisted.
  const trip = await service.generateAndSave("user-1", payload);
  assert.equal(saved.length, 1);
  assert.equal(trip._id, "trip-dataset-1");
  assert.equal(trip.aiResult.accommodation.price_per_night_npr, 3780);
  assert.equal(trip.aiResult.transportation.total_fare_npr, 783);
  assert.equal(trip.budgetBreakdown.accommodation, 3780);
  assert.equal(trip.budgetBreakdown.transport, 4332);
});

// Tests a 7-day Bhaktapur trip with sparse initial days to verify enrichment populates 21 unique map pins, hotel coordinates, and proper Lunch ordering.
test("enrichTripWithAiModels produces 7 distinct days of unique mappable pins, hotel coordinates, and lunch before 2:00 PM", async () => {
  // Build a 7-day Bhaktapur AI result where days 3 through 7 initially have empty activity lists and hotel coordinates are null.
  const aiResult = {
    input: { origin: "Kathmandu", destination: "Bhaktapur", number_of_days: 7, travelers: 2, budget_npr: 85000 },
    accommodation: {
      hotel_id: "HB1",
      hotel_name: "Bhaktapur Heritage Guest House",
      city: "Bhaktapur",
      rooms: 1,
      nights: 6,
      price_per_night_npr: 2800,
      total_cost_npr: 16800,
      latitude: null,
      longitude: null,
      price_source: "Yatra For Fun",
    },
    transportation: {
      origin: "Kathmandu",
      destination: "Bhaktapur",
      transport_type: "local_transit",
      source_type: "dotm_official_fare",
      fare_available: true,
      total_distance_km: 14,
      total_fare_npr: 50,
    },
    activities: {
      recommendations: [
        {
          attraction_id: "B1",
          attraction_name: "Bhaktapur Durbar Square",
          category: "Heritage",
          description: "Historic royal palace complex.",
          latitude: 27.672,
          longitude: 85.4281,
          visit_duration_hours: 2,
          estimated_cost_npr: 250,
          matched_interests: ["culture"],
          score: 0.95,
        },
        {
          attraction_id: "B2",
          attraction_name: "Taumadhi Square",
          category: "Heritage",
          description: "Home to Nyatapola Temple.",
          latitude: 27.6714,
          longitude: 85.4286,
          visit_duration_hours: 1.5,
          estimated_cost_npr: 150,
          matched_interests: ["culture"],
          score: 0.91,
        },
        {
          attraction_id: "B3",
          attraction_name: "Pottery Square",
          category: "Craft",
          description: "Traditional clay pottery square.",
          latitude: 27.67,
          longitude: 85.426,
          visit_duration_hours: 1.5,
          estimated_cost_npr: 100,
          matched_interests: ["culture"],
          score: 0.88,
        },
      ],
    },
    budget_optimization: {
      baseline_budget: { accommodation: 16800, food: 15400, transport: 4200, attractions: 1000, miscellaneous: 4200, total: 41600 },
      optimized_budget: { accommodation: 16800, food: 15400, transport: 4200, attractions: 1000, miscellaneous: 4200, total: 41600 },
    },
    final_itinerary: {
      origin: "Kathmandu",
      destination: "Bhaktapur",
      duration_days: 7,
      travelers: 2,
      days: [
        { day: 1, items: [{ attraction_id: "B1", attraction_name: "Bhaktapur Durbar Square", category: "Heritage", description: "Palace.", start_time: "9:00 AM", end_time: "11:00 AM", latitude: 27.672, longitude: 85.4281, matched_interests: ["culture"], score: 0.95 }] },
        { day: 2, items: [
          { attraction_id: "B2", attraction_name: "Taumadhi Square", category: "Heritage", description: "Square.", start_time: "9:00 AM", end_time: "11:00 AM", latitude: 27.6714, longitude: 85.4286, matched_interests: ["culture"], score: 0.91 },
          { attraction_id: "B3", attraction_name: "Pottery Square", category: "Craft", description: "Pottery.", start_time: "2:00 PM", end_time: "4:00 PM", latitude: 27.67, longitude: 85.426, matched_interests: ["culture"], score: 0.88 },
        ] },
        { day: 3, items: [] },
        { day: 4, items: [] },
        { day: 5, items: [] },
        { day: 6, items: [] },
        { day: 7, items: [] },
      ],
    },
  };

  const payload = {
    origin: "Kathmandu",
    destination: "Bhaktapur",
    season: "autumn",
    number_of_days: 7,
    travelers: 2,
    budget: 85000,
    interests: ["culture", "nature"],
    user_latitude: 27.672,
    user_longitude: 85.4281,
  };

  // Map and enrich the 7-day trip in offline mode so curated fallback stops and coordinates fill all empty days.
  const tripDoc = mapAiResultToTrip(aiResult, payload, "user-7");
  await enrichTripWithAiModels(tripDoc, payload, {
    generateResult: async () => {
      throw new Error("offline");
    },
  });

  // Verify all 7 days have 3 unique geocoded activities, Lunch appears before 2:00 PM, and hotel coordinates are populated.
  assert.equal(tripDoc.days.length, 7);
  const seenPinKeys = new Set();
  for (const day of tripDoc.days) {
    assert.equal(day.activities.length, 3, `Day ${day.day} must have 3 activities`);
    for (const act of day.activities) {
      assert.ok(Number.isFinite(act.coordinates?.latitude) && Number.isFinite(act.coordinates?.longitude));
      const key = `${act.title.toLowerCase()}_${act.coordinates.latitude.toFixed(4)}_${act.coordinates.longitude.toFixed(4)}`;
      assert.equal(seenPinKeys.has(key), false, `Duplicate pin key across 7 days: ${key}`);
      seenPinKeys.add(key);
    }

    const lunchIdx = day.schedule.findIndex((s) => /lunch/i.test(s.title));
    const twoPmIdx = day.schedule.findIndex((s) => s.startTime === "2:00 PM");
    assert.ok(lunchIdx > 0, `Day ${day.day} must include Lunch`);
    assert.ok(twoPmIdx > lunchIdx, `Day ${day.day} must place 12:30 PM Lunch (${lunchIdx}) before 2:00 PM stop (${twoPmIdx})`);
  }

  assert.equal(seenPinKeys.size, 21);
  assert.ok(Number.isFinite(tripDoc.accommodation?.latitude) && Number.isFinite(tripDoc.accommodation?.longitude));
  assert.ok(Number.isFinite(tripDoc.aiResult.accommodation.latitude) && Number.isFinite(tripDoc.aiResult.accommodation.longitude));
});
