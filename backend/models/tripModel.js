import mongoose from 'mongoose';

const activitySchema = new mongoose.Schema({
  startTime: String,
  title: String,
  description: String,
  estimatedCost: Number,
  location: String
});

const daySchema = new mongoose.Schema({
  day: Number,
  activities: [activitySchema]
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
  summary: String,
  estimatedBudget: Number,
  totalDays: Number,
  preferences: mongoose.Schema.Types.Mixed,
  days: [daySchema],
  status: {
    type: String,
    enum: ['draft', 'saved', 'completed'],
    default: 'saved'
  }
}, { timestamps: true });

const Trip = mongoose.model('Trip', tripSchema);
export default Trip;
