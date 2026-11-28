import mongoose from 'mongoose';

const activitySchema = new mongoose.Schema({
  startTime: String,
  endTime: String,
  title: String,
  description: String,
  estimatedCost: Number,
  attractionFeeStatus: String,
  location: String,
  travelInfo: String,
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

const daySchema = new mongoose.Schema({
  day: Number,
  activities: [activitySchema],
  schedule: [scheduleItemSchema],
});

const tripSchema = new mongoose.Schema({
  userId: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'User',
    required: true
  },
  title: {
    type: String,
    required: true
  },
  destination: String,
  travelType: { type: String, default: 'general' },
  summary: String,
  estimatedBudget: Number,
  budgetCurrency: { type: String, default: 'NPR' },
  budgetBreakdown: mongoose.Schema.Types.Mixed,
  budgetAllocation: mongoose.Schema.Types.Mixed,
  budgetRecommendations: mongoose.Schema.Types.Mixed,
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

const Trip = mongoose.model('Trip', tripSchema);
export default Trip;
