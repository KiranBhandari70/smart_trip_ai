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
let keepWarmTimer = null;
let lastHealthyAt = 0;
let lastHealthyUrl = "";

const RECENT_HEALTH_TTL_MS = 60_000;
const KEEP_WARM_INTERVAL_MS = 10 * 60 * 1000;

// Returns true when running inside `npm test` without full end-to-end AI spawning enabled.
const isUnitTestEnv = () =>
  (process.env.NODE_ENV === "test" || process.env.npm_lifecycle_event === "test") &&
  process.env.RUN_AI_E2E !== "1";

// Returns the configured Python AI base URL without any trailing slash.
const pythonBaseUrl = () => String(config.pythonAiBaseUrl || "").trim().replace(/\/+$/, "");

// Checks whether a URL points to local loopback rather than a hosted cloud service.
const isLocalPythonUrl = (base) => /^https?:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/i.test(base);

const markPythonHealthy = (base) => {
  lastHealthyUrl = base;
  lastHealthyAt = Date.now();
};

// Pings the Python `/health` endpoint and returns true when the service responds `{ status: "ok" }`.
export const checkPythonHealth = async (timeoutMs = 4000) => {
  const base = pythonBaseUrl();
  if (!base) return false;
  try {
    const response = await axios.get(`${base}/health`, { timeout: timeoutMs });
    if (response.data?.status === "ok") {
      markPythonHealthy(base);
      return true;
    }
    return false;
  } catch {
    return false;
  }
};

// Shared startup promise so concurrent API requests wait on the same Python boot/wake sequence.
let pythonStartingPromise = null;

// Ensures the Python AI microservice is online: spawns `.venv` locally or wakes up a sleeping remote cloud instance.
export const ensurePythonAiService = async () => {
  if (isUnitTestEnv()) {
    return false;
  }
  const base = pythonBaseUrl();
  if (!base) return false;

  // Skip redundant /health network round-trips when this URL responded within the last 60 seconds.
  if (lastHealthyUrl === base && Date.now() - lastHealthyAt < RECENT_HEALTH_TTL_MS) {
    return true;
  }
  if (await checkPythonHealth(isLocalPythonUrl(base) ? 2000 : 6000)) {
    return true;
  }
  if (pythonStartingPromise) return pythonStartingPromise;

  pythonStartingPromise = (async () => {
    try {
      // Remote hosted URL (e.g. Render): poll /health with cold-start patience so sleeping instances wake up cleanly.
      if (!isLocalPythonUrl(base)) {
        console.info(`[python-ai] waking remote itinerary service at ${base}...`);
        for (let attempt = 0; attempt < 6; attempt += 1) {
          if (await checkPythonHealth(15000)) {
            console.info(`[python-ai] remote itinerary service at ${base} is ready`);
            return true;
          }
          await new Promise((resolveWait) => setTimeout(resolveWait, 2000));
        }
        console.error(`[python-ai] remote itinerary service at ${base} did not respond to /health`);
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
        lastHealthyAt = 0;
      });
      for (let attempt = 0; attempt < 60; attempt += 1) {
        await new Promise((resolveWait) => setTimeout(resolveWait, 500));
        if (await checkPythonHealth(2000)) {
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

// Periodically pings a remote hosted Python service so it stays warm while Express is active.
export const startPythonKeepWarm = () => {
  if (isUnitTestEnv() || keepWarmTimer) return;
  const base = pythonBaseUrl();
  if (!base || isLocalPythonUrl(base)) return;
  keepWarmTimer = setInterval(() => {
    checkPythonHealth(15000).catch(() => {});
  }, KEEP_WARM_INTERVAL_MS);
  if (typeof keepWarmTimer.unref === "function") {
    keepWarmTimer.unref();
  }
};

// Returns true when an Axios failure looks like a transient cloud cold-start or gateway hiccup worth one retry.
const isTransientRemoteError = (cause, base) => {
  if (!base || isLocalPythonUrl(base) || isUnitTestEnv()) return false;
  if ((config.pythonAiTimeoutMs || 0) < 10000) return false;
  const status = cause?.response?.status;
  if (status === 502 || status === 503 || status === 504) return true;
  return cause?.code === "ECONNRESET" || cause?.code === "ECONNREFUSED" || cause?.code === "ETIMEDOUT";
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
  const base = pythonBaseUrl();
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
    let response;
    try {
      response = await axios.post(
        `${base}/validate-destination`,
        body,
        { timeout: config.pythonAiTimeoutMs, headers: { "Content-Type": "application/json" } },
      );
    } catch (firstErr) {
      if (!isTransientRemoteError(firstErr, base)) throw firstErr;
      lastHealthyAt = 0;
      await ensurePythonAiService();
      response = await axios.post(
        `${base}/validate-destination`,
        body,
        { timeout: config.pythonAiTimeoutMs, headers: { "Content-Type": "application/json" } },
      );
    }
    markPythonHealthy(base);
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
  const base = pythonBaseUrl();
  await ensurePythonAiService();
  const endpoint = `${base}/generate-itinerary`;
  if (config.nodeEnv !== "production" && !isUnitTestEnv()) {
    console.info(`[python-ai] POST ${endpoint}`);
  }
  let response;
  try {
    try {
      response = await axios.post(
        endpoint,
        payload,
        { timeout: config.pythonAiTimeoutMs, headers: { "Content-Type": "application/json" } },
      );
    } catch (firstErr) {
      if (!isTransientRemoteError(firstErr, base)) throw firstErr;
      console.warn(`[python-ai] transient error from ${endpoint}; waking service and retrying once...`);
      lastHealthyAt = 0;
      await ensurePythonAiService();
      response = await axios.post(
        endpoint,
        payload,
        { timeout: config.pythonAiTimeoutMs, headers: { "Content-Type": "application/json" } },
      );
    }
    markPythonHealthy(base);
  } catch (cause) {
    // Always log failure diagnostics outside unit tests so cloud/Render logs show the exact cause.
    if (!isUnitTestEnv()) {
      console.error(
        `[python-ai] request failed; endpoint=${endpoint}; status=${cause.response?.status ?? "none"}; ` +
        `code=${cause.code ?? "none"}; responseError=${cause.response?.data?.error ?? cause.message ?? "none"}`,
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
