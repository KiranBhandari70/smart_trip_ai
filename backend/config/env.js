// Centralized environment configuration for the Smart Trip AI backend.
// This file loads variables from the .env file and exports a clean config object with safe fallback defaults.

import dotenv from 'dotenv';

// Load key-value pairs from the .env file into process.env before reading them below.
dotenv.config();

const DEFAULT_RENDER_PYTHON_AI_URL = "https://smart-trip-ai-1.onrender.com";
const DEFAULT_LOCAL_PYTHON_AI_URL = "http://127.0.0.1:8001";

// Normalizes PYTHON_AI_BASE_URL and falls back to the hosted Render AI URL when running on Render.
export const resolvePythonAiBaseUrl = (env = process.env) => {
  const raw = String(env.PYTHON_AI_BASE_URL || "")
    .trim()
    .replace(/^['"]+|['"]+$/g, "")
    .replace(/\/+$/, "");
  const isPlaceholder = !raw || /^\.+$/.test(raw);
  const withProtocol = !isPlaceholder && !/^https?:\/\//i.test(raw)
    ? `https://${raw}`
    : raw;
  const isLoopback = /^https?:\/\/(127\.0\.0\.1|localhost)(:\d+)?$/i.test(withProtocol);
  if (env.RENDER && (isPlaceholder || isLoopback)) {
    return DEFAULT_RENDER_PYTHON_AI_URL;
  }
  return isPlaceholder ? DEFAULT_LOCAL_PYTHON_AI_URL : withProtocol;
};

// Parses PYTHON_AI_TIMEOUT_MS safely, ensuring enough headroom for Render cold starts in production.
const resolvePythonAiTimeoutMs = (env = process.env) => {
  const parsed = Number(String(env.PYTHON_AI_TIMEOUT_MS || "").trim());
  if (!Number.isFinite(parsed) || parsed <= 0) return 120000;
  return env.RENDER ? Math.max(parsed, 120000) : parsed;
};

// Parses EMAIL_PORT into a valid positive integer (handling trailing commas in .env) and defaults to 587.
export const resolveEmailPort = (env = process.env) => {
  const cleaned = String(env.EMAIL_PORT || "").replace(/,+$/, "").trim();
  if (!cleaned) return 587;
  const parsed = Number(cleaned);
  return Number.isInteger(parsed) && parsed > 0 ? parsed : 587;
};

const stripQuotes = (value) =>
  String(value || "").trim().replace(/^['"]+|['"]+$/g, "").trim();

// Normalizes EMAIL_WEBHOOK_URL: strips quotes, expands bare Google Apps Script deployment IDs, and fixes /dev -> /exec.
export const resolveEmailWebhookUrl = (rawValue) => {
  const cleaned = stripQuotes(rawValue);
  if (!cleaned) return undefined;
  if (/^AKfycb[\w-]+$/i.test(cleaned)) {
    return `https://script.google.com/macros/s/${cleaned}/exec`;
  }
  if (/^https:\/\/script\.google\.com\/macros\/s\/[^/]+\/dev$/i.test(cleaned)) {
    return cleaned.replace(/\/dev$/i, "/exec");
  }
  return cleaned;
};

// Normalizes an OpenAI-compatible base URL or completions URL so it always targets `/chat/completions`.
export const resolveOpenAiCompletionsUrl = (
  rawUrl,
  fallback = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1/chat/completions",
) => {
  const trimmed = stripQuotes(rawUrl).replace(/\/+$/, "");
  if (!trimmed) return fallback;
  return /\/chat\/completions$/i.test(trimmed) ? trimmed : `${trimmed}/chat/completions`;
};

// Export all server, database, JWT, email, LLM, and Python AI settings in one shared object.
export const config = {
  // Core server port, MongoDB URI, JWT authentication secrets, and CORS settings.
  port: process.env.PORT || 5000,
  mongodbUri: process.env.MONGODB_URI,
  jwtSecret: process.env.JWT_SECRET,
  jwtExpiresIn: process.env.JWT_EXPIRES_IN || '7d',
  nodeEnv: process.env.NODE_ENV,
  corsOrigin: process.env.CORS_ORIGIN,

  // Outbound email settings: supports HTTPS relays/APIs (port 443, ideal for Render) and SMTP via Nodemailer.
  emailHost: stripQuotes(process.env.EMAIL_HOST) || undefined,
  emailPort: resolveEmailPort(),
  emailSecure: process.env.EMAIL_SECURE === "true" || resolveEmailPort() === 465,
  emailUser: stripQuotes(process.env.EMAIL_USER) || undefined,
  emailPassword: stripQuotes(process.env.EMAIL_PASSWORD) || undefined,
  emailFrom: stripQuotes(process.env.EMAIL_FROM) || stripQuotes(process.env.EMAIL_USER) || undefined,
  emailFromName: stripQuotes(process.env.EMAIL_FROM_NAME) || "Smart Trip AI",
  emailWebhookUrl: resolveEmailWebhookUrl(process.env.EMAIL_WEBHOOK_URL),
  emailWebhookSecret: stripQuotes(process.env.EMAIL_WEBHOOK_SECRET) || undefined,
  brevoApiKey: stripQuotes(process.env.BREVO_API_KEY) || undefined,
  resendApiKey: stripQuotes(process.env.RESEND_API_KEY) || undefined,

  // API keys and model names for AI language models (Gemini, Qwen, and Groq) used in chat and narrative generation.
  geminiApiKey: process.env.GEMINI_API_KEY,
  geminiModel: process.env.GEMINI_MODEL || "gemini-2.5-flash",
  qwenApiKey: process.env.QWEN_API_KEY,
  qwenModel: process.env.QWEN_MODEL || "qwen-plus",
  qwenBaseUrl: resolveOpenAiCompletionsUrl(process.env.QWEN_BASE_URL),
  groqApiKey: process.env.GROQ_API_KEY,
  groqModel: process.env.GROQ_MODEL || "openai/gpt-oss-20b",
  // Default Nepal trip assumptions, Python AI service URL/timeout, and startup catalog sync toggle.
  defaultTripOrigin: process.env.DEFAULT_TRIP_ORIGIN || "Kathmandu",
  defaultTripDays: Number(process.env.DEFAULT_TRIP_DAYS || 3),
  pythonAiBaseUrl: resolvePythonAiBaseUrl(),
  pythonAiTimeoutMs: resolvePythonAiTimeoutMs(),
  travelCatalogSyncOnStart: process.env.TRAVEL_CATALOG_SYNC_ON_START !== "false",
};
