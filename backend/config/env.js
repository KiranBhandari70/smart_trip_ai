import dotenv from 'dotenv';

dotenv.config();

export const config = {
  port: process.env.PORT || 5000,
  mongodbUri: process.env.MONGODB_URI,
  jwtSecret: process.env.JWT_SECRET,
  jwtExpiresIn: process.env.JWT_EXPIRES_IN || '7d',
  nodeEnv: process.env.NODE_ENV,
  corsOrigin: process.env.CORS_ORIGIN,

  emailHost: process.env.EMAIL_HOST,
  emailPort: process.env.EMAIL_PORT ? String(process.env.EMAIL_PORT).replace(/,+$/, '').trim() : undefined,
  emailUser: process.env.EMAIL_USER,
  emailPassword: process.env.EMAIL_PASSWORD,

  geminiApiKey: process.env.GEMINI_API_KEY,
  geminiModel: process.env.GEMINI_MODEL || "gemini-2.5-flash",
  qwenApiKey: process.env.QWEN_API_KEY,
  qwenModel: process.env.QWEN_MODEL || "qwen-plus",
  qwenBaseUrl: process.env.QWEN_BASE_URL || "https://dashscope-intl.aliyuncs.com/compatible-mode/v1/chat/completions",
  groqApiKey: process.env.GROQ_API_KEY,
  groqModel: process.env.GROQ_MODEL || "openai/gpt-oss-20b",
  defaultTripOrigin: process.env.DEFAULT_TRIP_ORIGIN || "Kathmandu",
  defaultTripDays: Number(process.env.DEFAULT_TRIP_DAYS || 3),
  pythonAiBaseUrl: process.env.PYTHON_AI_BASE_URL || "http://127.0.0.1:8001",
  pythonAiTimeoutMs: Number(process.env.PYTHON_AI_TIMEOUT_MS || 120000),
  travelCatalogSyncOnStart: process.env.TRAVEL_CATALOG_SYNC_ON_START !== "false",
};
