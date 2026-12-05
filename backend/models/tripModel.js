// Mongoose data model for storing complete AI-generated and user-edited Nepal trip itineraries.
// Organizes each trip into daily plans containing sightseeing activities, timeline schedule items,
// budget breakdowns, hotels, restaurants, and transportation details.

import mongoose from 'mongoose';

// Sub-schema for an individual sightseeing attraction or activity planned within a day.
const activitySchema = new mongoose.Schema({
  // Planned time window, title, description, entry cost, and location details for the attraction.
  startTime: String,
  endTime: String,
  title: String,
  description: String,
  estimatedCost: Number,
  attractionFeeStatus: String,
  location: String,
  travelInfo: String,
  // Catalog reference ID, category, GPS coordinates, AI recommendation score, travel distance, and matched user interests.
  attractionId: mongoose.Schema.Types.Mixed,
  category: String,
  coordinates: mongoose.Schema.Types.Mixed,
  recommendationScore: Number,
  visitDurationHours: Number,
  distanceFromPreviousKm: Number,
  travelTimeHours: Number,
  matchedInterests: [String],
  matchesRequestedInterest: Boolean,
});

// Sub-schema for a chronological timeline block in a day (such as meals, transit, check-in, or sightseeing).
const scheduleItemSchema = new mongoose.Schema({
  startTime: String,
  endTime: String,
  title: String,
  description: String,
  kind: String,
  matchesRequestedInterest: Boolean,
  suggestedTime: Boolean,
  attractionId: mongoose.Schema.Types.Mixed,
  category: String,
  location: String,
  travelInfo: String,
  visitDurationHours: Number,
  estimatedCost: Number,
  attractionFeeStatus: String,
  matchedInterests: [String],
  isPrimary: Boolean,
}, { _id: false });

// Sub-schema grouping one day number with its main activities array and detailed schedule array.
const daySchema = new mongoose.Schema({
  day: Number,
  activities: [activitySchema],
  schedule: [scheduleItemSchema],
});

// Main Trip schema storing owner reference, destination, budget breakdown, logistics, daily plan, and save status.
const tripSchema = new mongoose.Schema({
  // User who owns this trip itinerary and display title shown in the app.
  userId: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'User',
    required: true
  },
  title: {
    type: String,
    required: true
  },
  // Core destination metadata, travel style, overview summary, and NPR budget breakdown fields.
  destination: String,
  travelType: { type: String, default: 'general' },
  summary: String,
  estimatedBudget: Number,
  budgetCurrency: { type: String, default: 'NPR' },
  budgetBreakdown: mongoose.Schema.Types.Mixed,
  budgetAllocation: mongoose.Schema.Types.Mixed,
  budgetRecommendations: mongoose.Schema.Types.Mixed,
  // Recommended restaurants, trip length, original user preferences, hotel, transport, day-by-day array, and lifecycle status.
  restaurants: [mongoose.Schema.Types.Mixed],
  totalDays: Number,
  preferences: mongoose.Schema.Types.Mixed,
  accommodation: mongoose.Schema.Types.Mixed,
  transportation: mongoose.Schema.Types.Mixed,
  days: [daySchema],
  aiResult: mongoose.Schema.Types.Mixed,
  status: {
    type: String,
    enum: ['upcoming', 'draft', 'saved', 'completed', 'archived'],
    default: 'saved'
  }
}, { timestamps: true });

// Compile and export the Trip model for saving and querying user itineraries.
const Trip = mongoose.model('Trip', tripSchema);
export default Trip;
