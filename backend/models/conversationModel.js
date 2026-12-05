// Mongoose data model for storing AI chat sessions in MongoDB.
// Each Conversation document tracks the user, current planning stage, extracted trip preferences,
// full message transcript, and the latest generated itinerary for that chat.

import mongoose from 'mongoose';

// Schema defining a single chat session between a traveler and the Smart Trip AI assistant.
const conversationSchema = new mongoose.Schema({
  // Reference to the User who owns this conversation, along with session status and sidebar title.
  userId: {
    type: mongoose.Schema.Types.ObjectId,
    ref: 'User',
    required: true
  },
  status: {
    type: String,
    enum: ['collecting', 'generating', 'completed'],
    default: 'collecting'
  },
  title: {
    type: String,
    default: 'New Chat'
  },
// Structured trip preferences gradually extracted from the user's chat messages.
preferences: {
  // Target destination in Nepal, starting city, and travel season.
  destination: {
    type: String,
    default: null,
  },

  origin: {
    type: String,
    default: null,
  },

  season: {
    type: String,
    default: null,
  },

  // Optional GPS coordinates (latitude and longitude) for the user's starting location.
  lat: {
    type: Number,
    default: null,
  },

  lon: {
    type: Number,
    default: null,
  },

  // Total trip budget amount and currency code (such as NPR).
  budget: {
    amount: {
      type: Number,
      default: null,
    },
    currency: {
      type: String,
      default: null,
    },
  },

  // Length of the trip (number of days and unit) plus optional calendar date text.
  duration: {
    value: {
      type: Number,
      default: null,
    },
    unit: {
      type: String,
      default: null,
    },
  },

  travelDates: {
    type: String,
    default: null,
  },

  // Group size, travel style (solo/couple/family/friends), hotel preference, and activity interests.
  travelers: {
    type: Number,
    default: null,
  },

  travelType: {
    type: String,
    default: null,
  },

  accommodation: {
    type: String,
    default: null,
  },

  interests: {
    type: [String],
    default: [],
  },
},
  // Ordered list of user and AI chat messages with timestamps, plus the most recent generated itinerary object.
  messages: [{
    sender: { type: String, enum: ['ai', 'user'] },
    text: { type: String },
    timestamp: { type: Date, default: Date.now }
  }],
  lastItinerary: { type: mongoose.Schema.Types.Mixed, default: null }
}, { timestamps: true });

// Compile and export the Conversation model for use in chat and trip services.
const Conversation = mongoose.model('Conversation', conversationSchema);
export default Conversation;
