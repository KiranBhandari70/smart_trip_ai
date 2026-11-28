/**
 * Shared business rules for SmartTrip planning limits.
 *
 * - SmartTrip plans short trips only: at most one month (30 days).
 * - A plan's estimated cost may come in below the traveler's budget, but it
 *   must never exceed the budget by more than 25% (e.g. NPR 50,000 -> 62,500).
 * - Budgets that cannot realistically cover the trip are rejected up front
 *   with a friendly message instead of producing an unrealistic plan.
 */

export const MAX_TRIP_DAYS = 30;
export const MAX_BUDGET_OVERRUN_RATIO = 1.25;

// Bare-minimum realistic spend in Nepal per traveler per day (shared room,
// local meals, local transport, and a share of the intercity bus fare).
export const MIN_BUDGET_PER_PERSON_PER_DAY_NPR = 2500;
// No trip — however short — can be planned below this amount.
export const MIN_TRIP_BUDGET_NPR = 5000;

export const BUDGET_TOO_LOW_CODE = "BUDGET_TOO_LOW";
export const TRIP_TOO_LONG_CODE = "TRIP_TOO_LONG";

const formatNpr = (value) => `NPR ${Math.round(Number(value) || 0).toLocaleString("en-IN")}`;

const roundUpToNearest = (value, step) => Math.ceil(value / step) * step;

export const maxAllowedBudget = (budget) => {
  const amount = Number(budget);
  return Number.isFinite(amount) && amount > 0
    ? Math.floor(amount * MAX_BUDGET_OVERRUN_RATIO)
    : null;
};

export const minimumBudgetFor = (days = 1, travelers = 1) => {
  const safeDays = Math.max(1, Math.round(Number(days) || 1));
  const safeTravelers = Math.max(1, Math.round(Number(travelers) || 1));
  return roundUpToNearest(
    Math.max(MIN_TRIP_BUDGET_NPR, safeDays * safeTravelers * MIN_BUDGET_PER_PERSON_PER_DAY_NPR),
    500,
  );
};

export const isBudgetTooLow = (budget, days = 1, travelers = 1) => {
  const amount = Number(budget);
  if (!Number.isFinite(amount) || amount <= 0) return false;
  return amount < minimumBudgetFor(days, travelers);
};

export const isTripTooLong = (days) => {
  const value = Number(days);
  return Number.isFinite(value) && value > MAX_TRIP_DAYS;
};

const describeTrip = (days, travelers) => {
  const parts = [];
  const d = Math.round(Number(days));
  const t = Math.round(Number(travelers));
  if (Number.isFinite(d) && d > 0) parts.push(`${d}-day`);
  parts.push("trip");
  if (Number.isFinite(t) && t > 0) parts.push(`for ${t} traveler${t > 1 ? "s" : ""}`);
  return parts.join(" ");
};

export const buildBudgetTooLowMessage = (budget, days = 1, travelers = 1) => {
  const minimum = minimumBudgetFor(days, travelers);
  return `Aww, ${formatNpr(budget)} is a little too tight for a ${describeTrip(days, travelers)} 🥺. ` +
    `To plan something comfortable and realistic in Nepal, you'd need around ${formatNpr(minimum)} or more. ` +
    "Could you try again with a bigger budget, a shorter trip, or fewer travelers? I'd love to plan it for you! ✨";
};

export const buildTripTooLongMessage = (days) => {
  const d = Math.round(Number(days));
  const ask = Number.isFinite(d) && d > 0 ? `${d} days sounds like an amazing adventure! 🌄 ` : "That sounds like an amazing adventure! 🌄 ";
  return `${ask}SmartTrip AI is made for short getaways, so I can plan trips of up to ${MAX_TRIP_DAYS} days (one month). ` +
    `Could you pick ${MAX_TRIP_DAYS} days or fewer and try again? 😊`;
};

const limitError = (message, code) => {
  const error = new Error(message);
  error.statusCode = 422;
  error.code = code;
  return error;
};

export const budgetTooLowError = (budget, days, travelers) =>
  limitError(buildBudgetTooLowMessage(budget, days, travelers), BUDGET_TOO_LOW_CODE);

export const tripTooLongError = (days) =>
  limitError(buildTripTooLongMessage(days), TRIP_TOO_LONG_CODE);
