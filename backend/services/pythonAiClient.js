import axios from "axios";
import { config } from "../config/env.js";

const SAFE_AI_ERRORS = new Set([
  "Requested destination is outside SmartTrip's seven trained districts or destination data.",
  "A transportation route is unavailable for the requested origin and destination.",
  "Accommodation is unavailable for the selected destination and preferences.",
  "Source-backed fixed trip costs exceed the available budget.",
  "The selected activities cannot be scheduled within the requested daily constraints.",
  "Itinerary generation is infeasible for the provided trip preferences.",
]);

export const validateDestination = async (destination) => {
  if (!config.pythonAiBaseUrl) {
    const error = new Error("Python itinerary service is not configured.");
    error.statusCode = 503;
    throw error;
  }
  try {
    const response = await axios.post(
      `${config.pythonAiBaseUrl.replace(/\/$/, "")}/validate-destination`,
      { destination },
      { timeout: config.pythonAiTimeoutMs, headers: { "Content-Type": "application/json" } },
    );
    if (response.data?.supported !== true || typeof response.data?.district_id !== "string") {
      const error = new Error("Python destination validation returned malformed data.");
      error.statusCode = 502;
      throw error;
    }
    return response.data;
  } catch (cause) {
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

export const getTravelCatalog = async () => {
  if (!config.pythonAiBaseUrl) {
    const error = new Error("Python itinerary service is not configured.");
    error.statusCode = 503;
    throw error;
  }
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

export const requestItinerary = async (payload) => {
  if (!config.pythonAiBaseUrl) {
    const error = new Error("Python itinerary service is not configured.");
    error.statusCode = 503;
    throw error;
  }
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
