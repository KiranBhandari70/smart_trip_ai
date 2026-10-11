import mongoose from 'mongoose';

const conversationSchema = new mongoose.Schema({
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
preferences: {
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

  lat: {
    type: Number,
    default: null,
  },

  lon: {
    type: Number,
    default: null,
  },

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
  messages: [{
    sender: { type: String, enum: ['ai', 'user'] },
    text: { type: String },
    timestamp: { type: Date, default: Date.now }
  }],
  lastItinerary: { type: mongoose.Schema.Types.Mixed, default: null }
}, { timestamps: true });

const Conversation = mongoose.model('Conversation', conversationSchema);
export default Conversation;
