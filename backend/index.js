import express from 'express';
import dotenv from 'dotenv';
import {config} from './config/env.js';
import cors from 'cors';

import connectDB from './config/db.js';
import authRoutes from './routes/authRoutes.js';
import chatRoutes from './routes/chatRoutes.js';
import errorHandler from './middlewares/errorMiddleware.js';
import cityRoutes from "./routes/DataSetRoutes/cityRoutes.js";
import attractionRoutes from "./routes/DataSetRoutes/touristAttractionRoutes.js";
import hotelRoutes from "./routes/DataSetRoutes/hotelRoutes.js";
import restaurantRoutes from "./routes/DataSetRoutes/restaurantRoutes.js";
import tripRoutes from "./routes/tripRoutes.js";
import testRoutes from "./routes/TestRoutes/testRoutes.js";
import weatherTestRoutes from "./routes/TestRoutes/weatherTestRoutes.js";
import aiTestRoutes from "./routes/TestRoutes/aiTestRoutes.js";

dotenv.config();

const app = express();

// Connect Database
connectDB();

// Middlewares
app.use(cors());
app.use(express.json());
app.use(express.urlencoded({ extended: true }));

// Routes
app.use('/api/auth', authRoutes);
app.use('/api/chat', chatRoutes);
app.use("/api/cities", cityRoutes);
app.use("/api/attractions", attractionRoutes);
app.use("/api/hotels", hotelRoutes);
app.use("/api/restaurants", restaurantRoutes);
app.use("/api/trips", tripRoutes);
app.use("/api/test", testRoutes);
app.use("/api/weather-test", weatherTestRoutes);
app.use("/api/ai-test", aiTestRoutes);

// Test Route
app.get('/', (req, res) => {
  res.json({
    success: true,
    message: 'Authentication API is running...',
  });
});

// Error Middleware (always last)
app.use(errorHandler);

// Start Server
const PORT = config.port;

app.listen(PORT, '0.0.0.0', () => {
  console.log(`🚀 Server is listening on http://0.0.0.0:${PORT}`);
  console.log(`📡 Local access: http://localhost:${PORT}`);
});

