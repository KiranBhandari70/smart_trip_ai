import mongoose from 'mongoose';
import bcrypt from 'bcryptjs';

const userSchema = new mongoose.Schema(
  {
    name: {
      type: String,
      required: [true, 'Name is required'],
      trim: true,
      minlength: [3, 'Name must be at least 3 characters long'],
      maxlength: [100, 'Name cannot exceed 100 characters'],
    },

    email: {
      type: String,
      required: [true, 'Email is required'],
      unique: true,
      lowercase: true,
      trim: true,
      match: [/^\S+@\S+\.\S+$/, 'Please enter a valid email address'],
    },

    password: {
      type: String,
      required: [true, 'Password is required'],
      minlength: [8, 'Password must be at least 8 characters long'],
      select: false,
    },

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

    travelPreferences: {
      budget: { type: Number, default: 30000 },
      interests: { type: [String], default: ['nature', 'culture'] },
      accommodationPreference: { type: String, default: 'Mid-range Hotel' },
      foodPreference: { type: String, default: 'Authentic Local & Nepali Thali' },
      defaultTravelers: { type: Number, default: 2 },
      travelType: { type: String, default: 'solo' },
    },

    wishlist: {
      type: [mongoose.Schema.Types.Mixed],
      default: [],
    },

    savedPlaces: {
      type: [mongoose.Schema.Types.Mixed],
      default: [],
    },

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

userSchema.pre('save', async function () {
  if (!this.isModified('password')) return;

  const salt = await bcrypt.genSalt(10);
  this.password = await bcrypt.hash(this.password, salt);
});

userSchema.methods.comparePassword = async function (enteredPassword) {
  return await bcrypt.compare(enteredPassword, this.password);
};

const User = mongoose.models.User || mongoose.model('User', userSchema);

export default User;
