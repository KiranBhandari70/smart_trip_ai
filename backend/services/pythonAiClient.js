import axios from "axios";
import { config } from "../config/env.js";

const SAFE_AI_ERRORS = new Set([
  "A transportation route is unavailable for the requested origin and destination.",
  "Accommodation is unavailable for the selected destination and preferences.",
  "Source-backed fixed trip costs exceed the available budget.",
  "The selected activities cannot be scheduled within the requested daily constraints.",
  "Itinerary generation is infeasible for the provided trip preferences.",
]);

export const requestItinerary = async (payload) => {
  if (!config.pythonAiBaseUrl) {
    const error = new Error("Python itinerary service is not configured.");
    error.statusCode = 503;
    throw error;
  }
  let response;
  try {
    response = await axios.post(
      `${config.pythonAiBaseUrl.replace(/\/$/, "")}/generate-itinerary`,
      payload,
      { timeout: config.pythonAiTimeoutMs, headers: { "Content-Type": "application/json" } },
    );
  } catch (cause) {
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
  return response.data;
};
