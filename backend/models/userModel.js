// Mongoose data model for Smart Trip AI user accounts.
// Stores login credentials, profile details, default Nepal travel preferences, saved wishlists,
// account deactivation state, and bcrypt password hashing hooks.

import mongoose from 'mongoose';
import bcrypt from 'bcryptjs';

// Schema defining user identity fields, authentication security rules, profile preferences, and account lifecycle dates.
const userSchema = new mongoose.Schema(
  {
    // Full display name of the user with length validation.
    name: {
      type: String,
      required: [true, 'Name is required'],
      trim: true,
      minlength: [3, 'Name must be at least 3 characters long'],
      maxlength: [100, 'Name cannot exceed 100 characters'],
    },

    // Unique lowercase email address used for login and OTP verification.
    email: {
      type: String,
      required: [true, 'Email is required'],
      unique: true,
      lowercase: true,
      trim: true,
      match: [/^\S+@\S+\.\S+$/, 'Please enter a valid email address'],
    },

    // Hashed account password (`select: false` hides it from normal MongoDB queries for security).
    password: {
      type: String,
      required: [true, 'Password is required'],
      minlength: [8, 'Password must be at least 8 characters long'],
      select: false,
    },

    // Email verification flag and optional public profile fields (avatar URL/base64, phone number, short bio).
    isVerified: {
      type: Boolean,
      default: false,
    },

    profilePicture: {
      type: String,
      default: '',
    },

    phone: {
      type: String,
      default: '',
      trim: true,
    },

    bio: {
      type: String,
      default: '',
      trim: true,
      maxlength: [300, 'Bio cannot exceed 300 characters'],
    },

    // Default Nepal travel preferences pre-filled when planning trips for this user.
    travelPreferences: {
      budget: { type: Number, default: 30000 },
      interests: { type: [String], default: ['nature', 'culture'] },
      accommodationPreference: { type: String, default: 'Mid-range Hotel' },
      foodPreference: { type: String, default: 'Authentic Local & Nepali Thali' },
      defaultTravelers: { type: Number, default: 2 },
      travelType: { type: String, default: 'solo' },
    },

    // Bookmarked wishlist items and saved places curated by the traveler in the mobile app.
    wishlist: {
      type: [mongoose.Schema.Types.Mixed],
      default: [],
    },

    savedPlaces: {
      type: [mongoose.Schema.Types.Mixed],
      default: [],
    },

    // Soft-deactivation status and 15-day scheduled permanent deletion timestamps.
    accountStatus: {
      type: String,
      enum: ['active', 'deactivated'],
      default: 'active',
    },

    deactivatedAt: {
      type: Date,
      default: null,
    },

    deletionScheduledFor: {
      type: Date,
      default: null,
    },
  },
  {
    timestamps: true,
  }
);

// Mongoose pre-save hook that automatically hashes the user's password with bcrypt whenever it is created or changed.
userSchema.pre('save', async function () {
  // Skip re-hashing if the password field was not modified during this save operation.
  if (!this.isModified('password')) return;

  // Generate a 10-round cryptographic salt and replace the plain-text password with its bcrypt hash.
  const salt = await bcrypt.genSalt(10);
  this.password = await bcrypt.hash(this.password, salt);
});

// Instance helper method that checks whether a plain-text login password matches the stored bcrypt hash.
userSchema.methods.comparePassword = async function (enteredPassword) {
  return await bcrypt.compare(enteredPassword, this.password);
};

// Reuse existing compiled User model if present, otherwise register and export it.
const User = mongoose.models.User || mongoose.model('User', userSchema);

export default User;
