// Backend unit and HTTP integration tests for the trip generation pipeline.
// Verifies request validation, AI payload mapping, MongoDB Trip persistence, Express controller envelopes,
// Python AI service HTTP adapters, JWT route protection, and optional end-to-end Python execution.
import test from "node:test";
import assert from "node:assert/strict";
import http from "node:http";
import { spawn } from "node:child_process";
import { setTimeout as delay } from "node:timers/promises";
import { resolve } from "node:path";
import express from "express";
import tripRoutes from "../routes/tripRoutes.js";
import { createGenerateTripController } from "../controllers/tripController.js";
import {
  buildAiRequest,
  createTripGenerationService,
  mapAiResultToTrip,
  validateTripRequest,
} from "../services/tripGenerationService.js";
import { requestItinerary, validateDestination } from "../services/pythonAiClient.js";
import { config, resolvePythonAiBaseUrl } from "../config/env.js";
import Trip from "../models/tripModel.js";
import User from "../models/userModel.js";
import jwt from "jsonwebtoken";

// Sample Express trip generation request body representing a 3-day Pokhara trip for 2 travelers.
const request = {
  origin: "Kathmandu",
  destination: "Pokhara",
  season: "autumn",
  number_of_days: 3,
  travelers: 2,
  budget: 30000,
  interests: ["nature", "culture"],
};

// Mock Python AI response with one unpriced day-1 attraction and baseline/optimized budget blocks.
const aiResult = {
  input: { destination: "Pokhara", number_of_days: 3 },
  final_itinerary: {
    duration_days: 3,
    days: [{ day: 1, items: [{
      attraction_id: "a1", attraction_name: "Lake", start_time: "9:30 AM",
      end_time: "1:00 PM", latitude: 28.2, longitude: 83.9,
      visit_duration_hours: 3.5, travel_time_hours: 0.5,
      matched_interests: ["nature"],
      distance_from_previous_km: 5, score: 0.9,
    }] }, { day: 2, items: [] }, { day: 3, items: [] }],
  },
  budget_optimization: {
    baseline_budget: { accommodation: 100, food: 200, transport: 50, attractions: 0, miscellaneous: 10, total: 360 },
    optimized_budget: { accommodation: 100, food: 200, transport: 50, attractions: 0, miscellaneous: 10, total: 360 },
    budget_semantics: { optimized_is_actual_spending: false },
    price_sources: { attraction_fee_status: "unknown", unpriced_attraction_ids: ["a1"] },
  },
};

// Tests that missing required fields throw a validation error and valid inputs include geocoded coordinates and default fare type.
test("rejects incomplete preferences and maps a valid request to Python names", async () => {
  assert.throws(() => validateTripRequest({}), /origin is required/);
  const payload = await buildAiRequest(request, async () => ({ latitude: 28.2, longitude: 83.9 }));
  assert.deepEqual(payload, {
    ...request,
    fare_type: "normal",
    user_latitude: 28.2,
    user_longitude: 83.9,
  });
});

// Tests that Python AI output maps cleanly to the MongoDB Trip schema while preserving unknown fee metadata and clean meal schedules.
test("maps estimate and allocation separately and preserves unknown price attribution", () => {
  const payload = { ...request, user_latitude: 28.2, user_longitude: 83.9 };
  const trip = mapAiResultToTrip(aiResult, payload, "user-1");
  assert.equal(trip.estimatedBudget, 360);
  assert.equal(trip.budgetBreakdown.total, 360);
  assert.equal(trip.budgetAllocation.total, 360);
  assert.equal(trip.days[0].activities[0].attractionFeeStatus, "unknown");
  assert.equal(trip.days[0].activities[0].estimatedCost, undefined);
  assert.equal(trip.days[0].activities[0].matchesRequestedInterest, true);
  assert.deepEqual(trip.days[0].schedule.map((item) => item.kind), ["meal", "activity", "meal"]);
  assert.equal(trip.days[0].schedule.find((item) => item.kind === "activity").matchesRequestedInterest, true);
  assert.equal(trip.days[0].schedule.some((item) => /lunch|return to your hotel/i.test(item.title)), false);
  assert.deepEqual(trip.aiResult.budget_optimization.price_sources.unpriced_attraction_ids, ["a1"]);
});

// Tests that generateAndSave calls the AI service and persists exactly one Trip document tied to the user ID.
test("generation persists exactly one existing Trip document after AI succeeds", async () => {
  const created = [];
  const service = createTripGenerationService({
    tripModel: { create: async (trip) => { created.push(trip); return { _id: "trip-1", ...trip }; } },
    aiRequest: async (payload) => { assert.equal(payload.number_of_days, 3); return aiResult; },
    coordinateResolver: async () => ({ latitude: 28.2, longitude: 83.9 }),
  });
  const trip = await service.generateAndSave("user-1", request);
  assert.equal(created.length, 1);
  assert.equal(trip._id, "trip-1");
  assert.equal(created[0].userId, "user-1");
  assert.equal(trip.title, "Trip to Pokhara");
});

// Tests the Express trip generation controller over a local HTTP server to confirm 201 status and response wrapping.
test("generation controller delegates once and uses the established response envelope", async (t) => {
  // Mount the controller on an ephemeral Express app with a mocked authenticated user.
  let calls = 0;
  const app = express();
  app.use(express.json());
  app.post("/generate", (req, res, next) => {
    req.user = { id: "user-9" };
    next();
  }, createGenerateTripController(async (userId, body) => {
    calls += 1;
    assert.equal(userId, "user-9");
    assert.equal(body.destination, "Pokhara");
    return { _id: "trip-2", destination: body.destination };
  }));
  const server = http.createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  t.after(() => server.close());
  // Send a POST request and verify HTTP 201 and the returned trip ID inside data.
  const response = await fetch(`http://127.0.0.1:${server.address().port}/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  assert.equal(response.status, 201);
  assert.equal((await response.json()).data._id, "trip-2");
  assert.equal(calls, 1);
});

// Tests that requestItinerary sends a POST request to /generate-itinerary on the configured Python AI base URL.
test("AI HTTP adapter posts to configured URL and returns JSON result", async (t) => {
  const server = http.createServer((req, res) => {
    assert.equal(req.url, "/generate-itinerary");
    let body = "";
    req.on("data", (chunk) => { body += chunk; });
    req.on("end", () => {
      assert.equal(JSON.parse(body).destination, "Pokhara");
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify(aiResult));
    });
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  t.after(() => server.close());
  const previousUrl = config.pythonAiBaseUrl;
  config.pythonAiBaseUrl = `http://127.0.0.1:${server.address().port}`;
  t.after(() => { config.pythonAiBaseUrl = previousUrl; });
  const result = await requestItinerary({ destination: "Pokhara" });
  assert.equal(result.final_itinerary.days.length, 3);
});

// Tests that validateDestination calls the Python /validate-destination endpoint and returns the matched district ID.
test("destination scope adapter calls Python's trained-data validator", async (t) => {
  const server = http.createServer((req, res) => {
    assert.equal(req.url, "/validate-destination");
    let body = "";
    req.on("data", (chunk) => { body += chunk; });
    req.on("end", () => {
      assert.equal(JSON.parse(body).destination, "Sandakpur");
      res.writeHead(200, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ supported: true, destination: "Sandakpur", district_id: "d007" }));
    });
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  t.after(() => server.close());
  const previousUrl = config.pythonAiBaseUrl;
  config.pythonAiBaseUrl = `http://127.0.0.1:${server.address().port}`;
  t.after(() => { config.pythonAiBaseUrl = previousUrl; });
  const result = await validateDestination("Sandakpur");
  assert.equal(result.district_id, "d007");
});

// Tests that when the Python validator returns HTTP 422 for an unsupported city like Paris, the Node client preserves statusCode 422.
test("destination scope adapter preserves Python's controlled out-of-scope error", async (t) => {
  const server = http.createServer((req, res) => {
    res.writeHead(422, { "Content-Type": "application/json" });
    res.end(JSON.stringify({ error: "Requested destination is outside SmartTrip's seven trained districts or destination data." }));
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  t.after(() => server.close());
  const previousUrl = config.pythonAiBaseUrl;
  config.pythonAiBaseUrl = `http://127.0.0.1:${server.address().port}`;
  t.after(() => { config.pythonAiBaseUrl = previousUrl; });
  await assert.rejects(validateDestination("Paris"), (error) => {
    assert.equal(error.statusCode, 422);
    assert.match(error.message, /outside SmartTrip's seven trained districts/);
    return true;
  });
});

// Tests that unauthenticated requests to POST /api/trips/generate are blocked with HTTP 401 Unauthorized.
test("existing trip routes still require authentication", async (t) => {
  const app = express();
  app.use(express.json());
  app.use("/api/trips", tripRoutes);
  const server = http.createServer(app);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  t.after(() => server.close());
  const response = await fetch(`http://127.0.0.1:${server.address().port}/api/trips/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });
  assert.equal(response.status, 401);
});

// Tests that null JSON payloads from Python become HTTP 502 Bad Gateway errors and hanging responses become HTTP 504 Gateway Timeout errors.
test("Python service malformed data and timeout become controlled errors", async (t) => {
  // Start a mock HTTP server that returns "null" normally or hangs indefinitely on /slow.
  const server = http.createServer((req, res) => {
    if (req.url.startsWith("/slow")) return;
    res.writeHead(200, { "Content-Type": "application/json" });
    res.end("null");
  });
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  t.after(() => server.closeAllConnections());
  t.after(() => server.close());
  const originalUrl = config.pythonAiBaseUrl;
  const originalTimeout = config.pythonAiTimeoutMs;
  config.pythonAiBaseUrl = `http://127.0.0.1:${server.address().port}`;
  config.pythonAiTimeoutMs = 25;
  t.after(() => {
    config.pythonAiBaseUrl = originalUrl;
    config.pythonAiTimeoutMs = originalTimeout;
  });
  // Verify null body maps to 502 and exceeding the 25ms timeout maps to 504.
  await assert.rejects(requestItinerary({}), (error) => error.statusCode === 502);
  config.pythonAiBaseUrl += "/slow";
  await assert.rejects(requestItinerary({}), (error) => error.statusCode === 504);
});

// Optional full end-to-end integration test (enabled via RUN_AI_E2E=1) spawning the real Python AI microservice and calling /api/trips/generate.
test("real Node to Python itinerary pipeline and trip mapping", {
  skip: process.env.RUN_AI_E2E !== "1",
}, async (t) => {
  // Spawn the Python HTTP service on local port 8019 and wait for its /health endpoint to report ready.
  const port = 8019;
  const python = spawn(process.env.PYTHON_EXECUTABLE || "python", ["-m", "http_service"], {
    cwd: resolve(process.cwd(), "../ai_agent"),
    env: { ...process.env, AI_AGENT_HOST: "127.0.0.1", AI_AGENT_PORT: String(port) },
    stdio: "ignore",
  });
  t.after(() => python.kill());
  const previousUrl = config.pythonAiBaseUrl;
  config.pythonAiBaseUrl = `http://127.0.0.1:${port}`;
  t.after(() => { config.pythonAiBaseUrl = previousUrl; });

  let healthy = false;
  for (let attempt = 0; attempt < 60; attempt += 1) {
    if (python.exitCode !== null) throw new Error("Python AI service exited before startup.");
    try {
      const response = await fetch(`${config.pythonAiBaseUrl}/health`);
      healthy = response.ok;
      if (healthy) break;
    } catch {}
    await delay(500);
  }
  assert.equal(healthy, true, "Python AI health endpoint did not become ready");

  // Stub Mongoose User and Trip methods so the Express route runs with a signed JWT without requiring live MongoDB.
  const created = [];
  const originalFindById = User.findById;
  const originalCreate = Trip.create;
  User.findById = async (id) => ({ _id: id, id });
  Trip.create = async (trip) => {
    created.push(trip);
    return { _id: "e2e-trip", ...trip };
  };
  t.after(() => {
    User.findById = originalFindById;
    Trip.create = originalCreate;
  });
  const app = express();
  app.use(express.json());
  app.use("/api/trips", tripRoutes);
  const backend = http.createServer(app);
  await new Promise((resolve) => backend.listen(0, "127.0.0.1", resolve));
  t.after(() => backend.close());
  // Request a 3-day Pokhara itinerary with a valid Bearer token and verify scheduled activities and budget metadata.
  const token = jwt.sign({ id: "e2e-user" }, config.jwtSecret, { expiresIn: "1m" });
  const response = await fetch(`http://127.0.0.1:${backend.address().port}/api/trips/generate`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      ...request,
      top_k: 16,
      user_latitude: 28.2096,
      user_longitude: 83.9856,
    }),
  });
  assert.equal(response.status, 201);
  const { data: result } = await response.json();
  assert.equal(result._id, "e2e-trip");
  assert.equal(created.length, 1);
  assert.equal(result.totalDays, 3);
  assert.ok(result.days.every((day) => day.schedule.filter((item) => item.kind === "activity").length >= 2),
    `Each day needs two scheduled activities; got ${JSON.stringify(result.days.map((day) => day.schedule.filter((item) => item.kind === "activity").length))}`);
  assert.ok(result.days.every((day) => day.activities.length === day.schedule.filter((item) => item.kind === "activity").length),
    "The editable/exportable activity list should match the visible schedule.");
  assert.ok(result.aiResult.budget_optimization.budget_semantics.optimized_is_actual_spending === false);
  assert.ok(result.aiResult.budget_optimization.price_sources.unpriced_attraction_ids.length > 0);
});

test("resolvePythonAiBaseUrl handles local defaults, missing protocols, and Render fallbacks", () => {
  assert.equal(resolvePythonAiBaseUrl({}), "http://127.0.0.1:8001");
  assert.equal(resolvePythonAiBaseUrl({ PYTHON_AI_BASE_URL: "...." }), "http://127.0.0.1:8001");
  assert.equal(resolvePythonAiBaseUrl({ RENDER: "true" }), "https://smart-trip-ai-1.onrender.com");
  assert.equal(
    resolvePythonAiBaseUrl({ RENDER: "true", PYTHON_AI_BASE_URL: "http://127.0.0.1:8001" }),
    "https://smart-trip-ai-1.onrender.com",
  );
  assert.equal(
    resolvePythonAiBaseUrl({ RENDER: "true", PYTHON_AI_BASE_URL: "smart-trip-ai-1.onrender.com/" }),
    "https://smart-trip-ai-1.onrender.com",
  );
});
