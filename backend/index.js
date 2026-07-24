import express from 'express';
import dotenv from 'dotenv';
import cors from 'cors';
import connectDB from './config/db.js';
import authRoutes from './routes/authroutes.js';
import chatRoutes from './routes/chatroutes.js';
import errorHandler from './middlewares/errormiddleware.js';
import cityRoutes from "./routes/cityRoutes.js";
import attractionRoutes from "./routes/touristattractionroutes.js";
import hotelRoutes from "./routes/hotelroutes.js";
import restaurantRoutes from "./routes/restaurantroutes.js";
import tripRoutes from "./routes/triproutes.js";
import testRoutes from "./routes/testroutes.js";
import weatherTestRoutes from "./routes/weathertestroutes.js";
import aiTestRoutes from "./routes/aiTestRoutes.js";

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
const PORT = process.env.PORT || 5000;

app.listen(PORT, '0.0.0.0', () => {
  console.log(`🚀 Server is listening on http://0.0.0.0:${PORT}`);
  console.log(`📡 Local access: http://localhost:${PORT}`);
});

