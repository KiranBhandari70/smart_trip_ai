// Main entry point for the Smart Trip AI Node.js and Express backend server.
// This file connects to MongoDB, ensures the Python AI itinerary service is running,
// registers all API routes and middlewares, and starts listening for client requests.

import express from 'express';
import { config } from './config/env.js';
import cors from 'cors';

import connectDB from './config/db.js';
import authRoutes from './routes/authRoutes.js';
import chatRoutes from './routes/chatRoutes.js';
import errorHandler from './middlewares/errorMiddleware.js';
import tripRoutes from './routes/tripRoutes.js';
import { syncTravelCatalog } from './services/travelCatalogService.js';
import { checkPythonHealth, ensurePythonAiService, startPythonKeepWarm } from './services/pythonAiClient.js';

// Create the main Express application instance.
const app = express();

// Connect to MongoDB first, then warm up the Python AI service and sync travel catalog data.
connectDB().then(async () => {
  // Make sure the Python AI microservice is awake and keep remote cloud instances warm.
  try {
    await ensurePythonAiService();
    startPythonKeepWarm();
  } catch (err) {
    console.error(`[python-ai] startup ensure failed: ${err.message}`);
  }
  // Skip automatic catalog syncing on startup if disabled in environment settings.
  if (!config.travelCatalogSyncOnStart) return;
  // Sync local Nepal destination, hotel, activity, and transport datasets into MongoDB.
  try {
    const result = await syncTravelCatalog();
    console.info(`[travel-catalog] synced ${result.total} records across ${Object.keys(result.counts).length} collections`);
  } catch (error) {
    console.error(`[travel-catalog] startup sync failed: ${error.message}`);
  }
});

// Configure Cross-Origin Resource Sharing (CORS) and request body parsers with a 10MB payload limit.
app.use(cors(config.corsOrigin && config.corsOrigin !== '*' ? { origin: config.corsOrigin } : undefined));
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true, limit: '10mb' }));

// Mount feature route modules for user authentication, AI chat conversations, and saved trips.
app.use('/api/auth', authRoutes);
app.use('/api/chat', chatRoutes);
app.use('/api/trips', tripRoutes);

// Health-check GET endpoint on the root path to verify that the backend API is alive.
app.get('/', (req, res) => {
  res.json({
    success: true,
    message: 'Smart Trip AI API is running...',
  });
});

// Diagnostic health endpoint verifying Express, active email transport type, and Python AI service connection.
app.get('/api/health', async (req, res) => {
  const pythonHealthy = await checkPythonHealth(8000);
  if (!pythonHealthy) {
    ensurePythonAiService().catch(() => {});
  }
  const emailTransport = config.emailWebhookUrl
    ? 'webhook'
    : config.brevoApiKey
      ? 'brevo'
      : config.resendApiKey
        ? 'resend'
        : config.emailHost
          ? 'smtp'
          : 'none';
  res.status(pythonHealthy ? 200 : 503).json({
    success: pythonHealthy,
    backend: 'ok',
    pythonAiHealthy: pythonHealthy,
    emailTransport,
  });
});

// Register the global error-handling middleware after all routes so it catches forwarded errors.
app.use(errorHandler);

// Read the configured port number and bind the HTTP server to all network interfaces.
const PORT = config.port;

app.listen(PORT, '0.0.0.0', () => {
  console.log(`Server is listening on http://0.0.0.0:${PORT}`);
  console.log(`Local access: http://localhost:${PORT}`);
});
