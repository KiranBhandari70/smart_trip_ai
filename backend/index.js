import express from 'express';
import { config } from './config/env.js';
import cors from 'cors';

import connectDB from './config/db.js';
import authRoutes from './routes/authRoutes.js';
import chatRoutes from './routes/chatRoutes.js';
import errorHandler from './middlewares/errorMiddleware.js';
import tripRoutes from './routes/tripRoutes.js';
import { syncTravelCatalog } from './services/travelCatalogService.js';
import { ensurePythonAiService } from './services/pythonAiClient.js';

const app = express();

// Connect Mongo, ensure Python AI service, and refresh the AI catalog snapshot.
connectDB().then(async () => {
  try {
    await ensurePythonAiService();
  } catch (err) {
    console.error(`[python-ai] startup ensure failed: ${err.message}`);
  }
  if (!config.travelCatalogSyncOnStart) return;
  try {
    const result = await syncTravelCatalog();
    console.info(`[travel-catalog] synced ${result.total} records across ${Object.keys(result.counts).length} collections`);
  } catch (error) {
    console.error(`[travel-catalog] startup sync failed: ${error.message}`);
  }
});

// Middlewares
app.use(cors(config.corsOrigin && config.corsOrigin !== '*' ? { origin: config.corsOrigin } : undefined));
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true, limit: '10mb' }));

// Routes
app.use('/api/auth', authRoutes);
app.use('/api/chat', chatRoutes);
app.use('/api/trips', tripRoutes);

// Health / Root Route
app.get('/', (req, res) => {
  res.json({
    success: true,
    message: 'Smart Trip AI API is running...',
  });
});

// Error Middleware (always last)
app.use(errorHandler);

const PORT = config.port;

app.listen(PORT, '0.0.0.0', () => {
  console.log(`Server is listening on http://0.0.0.0:${PORT}`);
  console.log(`Local access: http://localhost:${PORT}`);
});
