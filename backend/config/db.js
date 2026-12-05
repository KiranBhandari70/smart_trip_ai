// Database connection setup for the Smart Trip AI backend.
// This file uses Mongoose to connect our Node.js server to MongoDB using the URI from environment settings.

import mongoose from 'mongoose';
import { config } from '../config/env.js';

// Asynchronously opens a connection to MongoDB and stops the server process if the connection fails.
const connectDB = async () => {
  try {
    // Connect to the MongoDB database using the configured connection string.
    const conn = await mongoose.connect(config.mongodbUri);
    console.log(`✅ MongoDB Connected: ${conn.connection.host}`);
  } catch (error) {
    // Log the connection error and exit with failure code 1 because the API cannot run without MongoDB.
    console.error(`❌ MongoDB Connection Error: ${error.message}`);
    process.exit(1);
  }
};

export default connectDB;