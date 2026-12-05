// This service connects the Node.js backend to Smart Trip AI's Python AI microservice (`ai_agent/http_service.py`).
// It checks whether the Python server is running, automatically spawns it from the local `.venv` when needed,
// and exposes HTTP wrappers for destination validation, travel catalog syncing, and ML-backed itinerary generation.

import axios from "axios";
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { config } from "../config/env.js";

// Holds a reference to the child Python HTTP process if Node.js auto-started it.
let pythonProcess = null;

// Returns the configured Python AI base URL without any trailing slash.
const pythonBaseUrl = () => String(config.pythonAiBaseUrl || "").replace(/\/$/, "");

// Pings the Python `/health` endpoint with a 2-second timeout and returns true when the service responds `{ status: "ok" }`.
const pythonHealthOk = async () => {
  try {
    const response = await axios.get(`${pythonBaseUrl()}/health`, { timeout: 2000 });
    return response.data?.status === "ok";
  } catch {
    return false;
  }
};

// Shared startup promise so concurrent API requests wait on the same Python boot sequence instead of spawning duplicates.
let pythonStartingPromise = null;

// Ensures the local Python AI microservice is online, automatically launching `python -m http_service` if it is not running yet.
export const ensurePythonAiService = async () => {
  // Skip auto-spawning during unit tests unless end-to-end AI testing (`RUN_AI_E2E=1`) is explicitly enabled.
  if (
    (process.env.NODE_ENV === "test" || process.env.npm_lifecycle_event === "test") &&
    process.env.RUN_AI_E2E !== "1"
  ) {
    return false;
  }
  if (await pythonHealthOk()) return true;
  if (pythonStartingPromise) return pythonStartingPromise;

  pythonStartingPromise = (async () => {
    try {
      // Only auto-start when the configured URL points to localhost or 127.0.0.1.
      const base = pythonBaseUrl();
      if (!/^https?:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/i.test(base)) {
        console.error("[python-ai] itinerary service is not running and is not a local URL, so it was not started.");
        return false;
      }
      // Locate the Python executable inside `ai_agent/.venv` (handling both Windows and Unix paths).
      const aiDir = resolve(fileURLToPath(new URL(".", import.meta.url)), "../../ai_agent");
      const python = process.env.PYTHON_EXECUTABLE || (process.platform === "win32"
        ? resolve(aiDir, ".venv", "Scripts", "python.exe")
        : resolve(aiDir, ".venv", "bin", "python"));
      if (!existsSync(python)) {
        console.error(`[python-ai] virtualenv not found at ${python}`);
        return false;
      }
      // Spawn the Python HTTP server on the configured port and poll `/health` for up to 30 seconds until ready.
      const port = new URL(base).port || "8001";
      console.info(`[python-ai] starting itinerary service on port ${port}...`);
      pythonProcess = spawn(python, ["-u", "-m", "http_service"], {
        cwd: aiDir,
        env: { ...process.env, AI_AGENT_HOST: "127.0.0.1", AI_AGENT_PORT: String(port) },
        stdio: "inherit",
        windowsHide: true,
      });
      pythonProcess.on("exit", (code) => {
        console.error(`[python-ai] process exited; code=${code}`);
        pythonProcess = null;
      });
      for (let attempt = 0; attempt < 60; attempt += 1) {
        await new Promise((resolveWait) => setTimeout(resolveWait, 500));
        if (await pythonHealthOk()) {
          console.info("[python-ai] itinerary service is ready");
          return true;
        }
      }
      console.error("[python-ai] itinerary service did not become ready");
      return false;
    } finally {
      pythonStartingPromise = null;
    }
  })();

  return pythonStartingPromise;
};

// Whitelist of known domain error messages from the Python service that are safe to surface directly to callers.
const SAFE_AI_ERRORS = new Set([
  "Requested destination is outside SmartTrip's seven trained districts or destination data.",
  "A transportation route is unavailable for the requested origin and destination.",
  "Accommodation is unavailable for the selected destination and preferences.",
  "Source-backed fixed trip costs exceed the available budget.",
  "The selected activities cannot be scheduled within the requested daily constraints.",
  "Itinerary generation is infeasible for the provided trip preferences.",
]);

// Calls Python `/validate-destination` to check if a destination (and optional GPS coordinates) falls inside the 7 trained districts.
export const validateDestination = async (destination, coordinates = null) => {
  if (!config.pythonAiBaseUrl) {
    const error = new Error("Python itinerary service is not configured.");
    error.statusCode = 503;
    throw error;
  }
  await ensurePythonAiService();
  try {
    // Include latitude and longitude when available so Python can resolve smaller villages or treks to their district polygon.
    const body =
      coordinates &&
      Number.isFinite(coordinates.latitude) &&
      Number.isFinite(coordinates.longitude)
        ? {
            destination,
            latitude: coordinates.latitude,
            longitude: coordinates.longitude,
          }
        : { destination };
    const response = await axios.post(
      `${config.pythonAiBaseUrl.replace(/\/$/, "")}/validate-destination`,
      body,
      { timeout: config.pythonAiTimeoutMs, headers: { "Content-Type": "application/json" } },
    );
    if (response.data?.supported !== true || typeof response.data?.district_id !== "string") {
      const error = new Error("Python destination validation returned malformed data.");
      error.statusCode = 502;
      throw error;
    }
    return response.data;
  } catch (cause) {
    // Translate axios timeout, 422 validation errors, or connection errors into clean HTTP status codes.
    if (cause.statusCode) throw cause;
    const pythonMessage = cause.response?.data?.error;
    const message = SAFE_AI_ERRORS.has(pythonMessage)
      ? pythonMessage
      : cause.code === "ECONNABORTED"
        ? "Python itinerary service timed out."
        : cause.response?.status === 422
          ? "Python service rejected destination validation."
          : "Python itinerary service is unavailable.";
    const error = new Error(message);
    error.statusCode = cause.code === "ECONNABORTED" ? 504 : cause.response?.status === 422 ? 422 : 503;
    throw error;
  }
};

// Fetches the full trained Nepal travel catalog (districts, destinations, attractions, hotels, transport, food) from Python `/catalog`.
export const getTravelCatalog = async () => {
  if (!config.pythonAiBaseUrl) {
    const error = new Error("Python itinerary service is not configured.");
    error.statusCode = 503;
    throw error;
  }
  await ensurePythonAiService();
  try {
    const response = await axios.get(
      `${config.pythonAiBaseUrl.replace(/\/$/, "")}/catalog`,
      { timeout: config.pythonAiTimeoutMs },
    );
    const catalog = response.data;
    if (!catalog || !Array.isArray(catalog.districts) || !Array.isArray(catalog.destinations) || !Array.isArray(catalog.attractions)) {
      const error = new Error("Python travel catalog returned malformed data.");
      error.statusCode = 502;
      throw error;
    }
    return catalog;
  } catch (cause) {
    if (cause.statusCode) throw cause;
    const error = new Error("Python travel catalog is unavailable.");
    error.statusCode = cause.code === "ECONNABORTED" ? 504 : 503;
    throw error;
  }
};

// Sends validated trip preferences to Python `/generate-itinerary` and returns the ML-ranked itinerary, transport, hotel, and budget plan.
export const requestItinerary = async (payload) => {
  if (!config.pythonAiBaseUrl) {
    const error = new Error("Python itinerary service is not configured.");
    error.statusCode = 503;
    throw error;
  }
  await ensurePythonAiService();
  const endpoint = `${config.pythonAiBaseUrl.replace(/\/$/, "")}/generate-itinerary`;
  if (config.nodeEnv !== "production") {
    console.info(`[python-ai] POST ${endpoint}`);
  }
  let response;
  try {
    response = await axios.post(
      endpoint,
      payload,
      { timeout: config.pythonAiTimeoutMs, headers: { "Content-Type": "application/json" } },
    );
  } catch (cause) {
    // Log diagnostic details in non-production and map Python 422/5xx/timeout errors to safe user-facing HTTP errors.
    if (config.nodeEnv !== "production") {
      console.error(
        `[python-ai] request failed; status=${cause.response?.status ?? "none"}; ` +
        `code=${cause.code ?? "none"}; responseError=${cause.response?.data?.error ?? "none"}`,
      );
    }
    const pythonMessage = cause.response?.data?.error;
    const safeDomainMessage = SAFE_AI_ERRORS.has(pythonMessage) ? pythonMessage : null;
    const message = cause.code === "ECONNABORTED"
      ? "Python itinerary service timed out."
      : cause.response?.status === 422
        ? safeDomainMessage || "Python itinerary service rejected the trip preferences."
        : cause.response?.status >= 500
          ? "Python itinerary generation failed."
          : "Python itinerary service is unavailable.";
    const error = new Error(message);
    error.statusCode = cause.code === "ECONNABORTED" ? 504 : cause.response?.status === 422 ? 422 : 503;
    throw error;
  }
  // Ensure the Python response is a valid JSON object before returning it to the trip generation pipeline.
  if (!response.data || typeof response.data !== "object" || Array.isArray(response.data)) {
    const error = new Error("Python itinerary service returned malformed data.");
    error.statusCode = 502;
    throw error;
  }
  if (config.nodeEnv !== "production") {
    console.info(`[python-ai] response status=${response.status}`);
  }
  return response.data;
};
