// Validation constants, budget calculators, and friendly error builders for Nepal trip limits.
// Ensures requested trips stay within realistic bounds (up to 30 days and at least NPR 2,500 per person per day).

// Maximum allowed trip duration (30 days), budget flexibility ratio (25%), minimum NPR floors, and error codes.
export const MAX_TRIP_DAYS = 30;
export const MAX_BUDGET_OVERRUN_RATIO = 1.25;

export const MIN_BUDGET_PER_PERSON_PER_DAY_NPR = 2500;
export const MIN_TRIP_BUDGET_NPR = 5000;

export const BUDGET_TOO_LOW_CODE = "BUDGET_TOO_LOW";
export const TRIP_TOO_LONG_CODE = "TRIP_TOO_LONG";

// Formats a numeric amount as a readable Nepali Rupee string using South Asian comma grouping (e.g., NPR 15,000).
const formatNpr = (value) => `NPR ${Math.round(Number(value) || 0).toLocaleString("en-IN")}`;

// Rounds a number upward to the nearest clean multiple (such as the nearest 500 NPR).
const roundUpToNearest = (value, step) => Math.ceil(value / step) * step;

// Calculates the upper ceiling (125% of user budget) that the planner may consider before rejecting an itinerary.
export const maxAllowedBudget = (budget) => {
  const amount = Number(budget);
  return Number.isFinite(amount) && amount > 0
    ? Math.floor(amount * MAX_BUDGET_OVERRUN_RATIO)
    : null;
};

// Computes the minimum realistic NPR budget needed for the given number of days and travelers, rounded up to 500 NPR.
export const minimumBudgetFor = (days = 1, travelers = 1) => {
  const safeDays = Math.max(1, Math.round(Number(days) || 1));
  const safeTravelers = Math.max(1, Math.round(Number(travelers) || 1));
  return roundUpToNearest(
    Math.max(MIN_TRIP_BUDGET_NPR, safeDays * safeTravelers * MIN_BUDGET_PER_PERSON_PER_DAY_NPR),
    500,
  );
};

// Returns true when a positive user budget falls below the minimum realistic NPR threshold for that trip size.
export const isBudgetTooLow = (budget, days = 1, travelers = 1) => {
  const amount = Number(budget);
  if (!Number.isFinite(amount) || amount <= 0) return false;
  return amount < minimumBudgetFor(days, travelers);
};

// Returns true when the requested trip duration exceeds our 30-day maximum limit.
export const isTripTooLong = (days) => {
  const value = Number(days);
  return Number.isFinite(value) && value > MAX_TRIP_DAYS;
};

// Builds a short human-readable phrase like "3-day trip for 2 travelers" for chat feedback messages.
const describeTrip = (days, travelers) => {
  const parts = [];
  const d = Math.round(Number(days));
  const t = Math.round(Number(travelers));
  if (Number.isFinite(d) && d > 0) parts.push(`${d}-day`);
  parts.push("trip");
  if (Number.isFinite(t) && t > 0) parts.push(`for ${t} traveler${t > 1 ? "s" : ""}`);
  return parts.join(" ");
};

// Builds a polite conversational explanation telling the traveler why their budget is too low and suggesting a realistic minimum.
export const buildBudgetTooLowMessage = (budget, days = 1, travelers = 1) => {
  const minimum = minimumBudgetFor(days, travelers);
  return `Aww, ${formatNpr(budget)} is a little too tight for a ${describeTrip(days, travelers)} 🥺. ` +
    `To plan something comfortable and realistic in Nepal, you'd need around ${formatNpr(minimum)} or more. ` +
    "Could you try again with a bigger budget, a shorter trip, or fewer travelers? I'd love to plan it for you! ✨";
};

// Builds a polite conversational message explaining that Smart Trip AI plans getaways up to 30 days.
export const buildTripTooLongMessage = (days) => {
  const d = Math.round(Number(days));
  const ask = Number.isFinite(d) && d > 0 ? `${d} days sounds like an amazing adventure! 🌄 ` : "That sounds like an amazing adventure! 🌄 ";
  return `${ask}SmartTrip AI is made for short getaways, so I can plan trips of up to ${MAX_TRIP_DAYS} days (one month). ` +
    `Could you pick ${MAX_TRIP_DAYS} days or fewer and try again? 😊`;
};

// Internal helper that creates an HTTP 422 Error object tagged with a machine-readable limit error code.
const limitError = (message, code) => {
  const error = new Error(message);
  error.statusCode = 422;
  error.code = code;
  return error;
};

// Exports ready-to-throw HTTP 422 Error builders for low-budget and overly long trip requests.
export const budgetTooLowError = (budget, days, travelers) =>
  limitError(buildBudgetTooLowMessage(budget, days, travelers), BUDGET_TOO_LOW_CODE);

export const tripTooLongError = (days) =>
  limitError(buildTripTooLongMessage(days), TRIP_TOO_LONG_CODE);
