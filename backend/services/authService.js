import User from '../models/userModel.js';
import OTP from '../models/otpModel.js';
import Trip from '../models/tripModel.js';
import Conversation from '../models/conversationModel.js';
import generateToken from '../utils/generateToken.js';
import sendEmail from '../utils/sendEmail.js';

const FIFTEEN_DAYS_MS = 15 * 24 * 60 * 60 * 1000;

const createHttpError = (message, statusCode = 400) => {
  const error = new Error(message);
  error.statusCode = statusCode;
  return error;
};

const formatUserResponse = (user, extra = {}) => ({
  id: user._id,
  _id: user._id,
  name: user.name,
  email: user.email,
  profilePicture: user.profilePicture || '',
  phone: user.phone || '',
  bio: user.bio || '',
  travelPreferences: user.travelPreferences || {
    budget: 30000,
    interests: ['nature', 'culture'],
    accommodationPreference: 'Mid-range Hotel',
    foodPreference: 'Authentic Local & Nepali Thali',
    defaultTravelers: 2,
    travelType: 'solo',
  },
  wishlist: Array.isArray(user.wishlist) ? user.wishlist : [],
  savedPlaces: Array.isArray(user.savedPlaces) ? user.savedPlaces : [],
  accountStatus: user.accountStatus || 'active',
  deactivatedAt: user.deactivatedAt || null,
  deletionScheduledFor: user.deletionScheduledFor || null,
  createdAt: user.createdAt,
  ...extra,
});

export const purgeExpiredDeactivatedAccounts = async () => {
  try {
    const expiredUsers = await User.find({
      accountStatus: 'deactivated',
      deletionScheduledFor: { $ne: null, $lte: new Date() },
    }).select('_id');

    for (const expired of expiredUsers) {
      await Trip.deleteMany({ userId: expired._id });
      await Conversation.deleteMany({ userId: expired._id });
      await User.deleteOne({ _id: expired._id });
    }
  } catch {
    // Non-fatal background cleanup
  }
};

const handleDeactivatedUserOnLogin = async (user) => {
  if (user.accountStatus !== 'deactivated') return false;

  const now = new Date();
  const scheduled = user.deletionScheduledFor
    ? new Date(user.deletionScheduledFor)
    : new Date(new Date(user.deactivatedAt || now).getTime() + FIFTEEN_DAYS_MS);

  if (now >= scheduled) {
    await Trip.deleteMany({ userId: user._id });
    await Conversation.deleteMany({ userId: user._id });
    await User.deleteOne({ _id: user._id });
    throw createHttpError(
      'Your account was deactivated for more than 15 days without login and has been permanently deleted.',
      410,
    );
  }

  user.accountStatus = 'active';
  user.deactivatedAt = null;
  user.deletionScheduledFor = null;
  await user.save();
  return true;
};

export const sendRegistrationOTP = async ({ name, email }) => {
  await purgeExpiredDeactivatedAccounts();
  const existingUser = await User.findOne({ email });
  if (existingUser) {
    throw createHttpError('Email already exists', 400);
  }

  const otp = Math.floor(100000 + Math.random() * 900000).toString();

  await OTP.findOneAndUpdate(
    { email },
    { otp, createdAt: Date.now() },
    { upsert: true, new: true }
  );

  try {
    await sendEmail({
      email,
      subject: 'Smart Trip AI - Verification Code',
      message: `Hello ${name}, your verification code is ${otp}. It expires in 5 minutes.`,
      html: `<h3>Welcome to Smart Trip AI</h3><p>Hello ${name},</p><p>Your verification code is: <b>${otp}</b></p><p>This code expires in 5 minutes.</p>`,
    });
  } catch (error) {
    console.error('Email Error:', error);
    throw createHttpError('Failed to send verification email', 502);
  }
};

export const sendPasswordResetOTP = async ({ email }) => {
  const user = await User.findOne({ email });
  if (!user) {
    throw createHttpError('No user found with this email', 404);
  }

  const otp = Math.floor(100000 + Math.random() * 900000).toString();

  await OTP.findOneAndUpdate(
    { email },
    { otp, createdAt: Date.now() },
    { upsert: true, new: true }
  );

  try {
    await sendEmail({
      email,
      subject: 'Smart Trip AI - Password Reset Code',
      message: `Your password reset code is ${otp}. It expires in 5 minutes.`,
      html: `<h3>Password Reset</h3><p>Your password reset code is: <b>${otp}</b></p><p>This code expires in 5 minutes.</p>`,
    });
  } catch (error) {
    console.error('Email Error:', error);
    throw createHttpError('Failed to send reset email', 502);
  }
};

export const resetPasswordWithOTP = async ({ email, otp, password }) => {
  const otpRecord = await OTP.findOne({ email, otp });

  if (!otpRecord) {
    throw createHttpError('Invalid or expired OTP', 400);
  }

  const user = await User.findOne({ email });
  if (!user) {
    throw createHttpError('User not found', 404);
  }

  user.password = password;
  await user.save();

  await OTP.deleteOne({ _id: otpRecord._id });
};

export const verifyOTPAndRegister = async ({ name, email, password, otp }) => {
  const otpRecord = await OTP.findOne({ email, otp });

  if (!otpRecord) {
    throw createHttpError('Invalid or expired OTP', 400);
  }

  const user = await User.create({
    name,
    email,
    password,
    isVerified: true,
  });

  await OTP.deleteOne({ _id: otpRecord._id });

  const token = generateToken(user._id);

  return {
    token,
    user: formatUserResponse(user),
  };
};

export const register = async ({ name, email, password }) => {
  await purgeExpiredDeactivatedAccounts();
  const existingUser = await User.findOne({ email });

  if (existingUser) {
    throw createHttpError('Email already exists', 400);
  }

  const user = await User.create({
    name,
    email,
    password,
  });

  const token = generateToken(user._id);

  return {
    token,
    user: formatUserResponse(user),
  };
};

export const googleLogin = async ({ name, email }) => {
  if (!email) {
    throw createHttpError('Email is required for Google login', 400);
  }
  await purgeExpiredDeactivatedAccounts();
  let user = await User.findOne({ email });
  let reactivated = false;

  if (!user) {
    user = await User.create({
      name: name || email.split('@')[0],
      email,
      password: Math.random().toString(36).slice(-10),
      isVerified: true,
    });
  } else {
    reactivated = await handleDeactivatedUserOnLogin(user);
  }

  const token = generateToken(user._id);

  return {
    token,
    reactivated,
    user: formatUserResponse(user, { reactivated }),
  };
};

export const login = async ({ email, password }) => {
  await purgeExpiredDeactivatedAccounts();
  const user = await User.findOne({ email }).select('+password');

  if (!user) {
    throw createHttpError('Invalid credentials', 401);
  }

  const match = await user.comparePassword(password);

  if (!match) {
    throw createHttpError('Invalid credentials', 401);
  }

  const reactivated = await handleDeactivatedUserOnLogin(user);
  const token = generateToken(user._id);

  return {
    token,
    reactivated,
    user: formatUserResponse(user, { reactivated }),
  };
};

export const updateUserProfile = async (userId, payload = {}) => {
  const user = await User.findById(userId);
  if (!user) {
    throw createHttpError('User not found', 404);
  }

  if (typeof payload.name === 'string' && payload.name.trim().length >= 3) {
    user.name = payload.name.trim();
  }
  if (typeof payload.phone === 'string') {
    user.phone = payload.phone.trim();
  }
  if (typeof payload.bio === 'string') {
    user.bio = payload.bio.trim().slice(0, 300);
  }
  if (typeof payload.profilePicture === 'string') {
    user.profilePicture = payload.profilePicture;
  }
  if (payload.travelPreferences && typeof payload.travelPreferences === 'object') {
    const prefs = payload.travelPreferences;
    user.travelPreferences = {
      budget: Number.isFinite(Number(prefs.budget)) && Number(prefs.budget) > 0
        ? Number(prefs.budget)
        : (user.travelPreferences?.budget ?? 30000),
      interests: Array.isArray(prefs.interests)
        ? prefs.interests.map((i) => String(i).trim()).filter(Boolean)
        : (user.travelPreferences?.interests ?? ['nature', 'culture']),
      accommodationPreference: typeof prefs.accommodationPreference === 'string'
        ? prefs.accommodationPreference.trim()
        : (user.travelPreferences?.accommodationPreference ?? 'Mid-range Hotel'),
      foodPreference: typeof prefs.foodPreference === 'string'
        ? prefs.foodPreference.trim()
        : (user.travelPreferences?.foodPreference ?? 'Authentic Local & Nepali Thali'),
      defaultTravelers: Number.isFinite(Number(prefs.defaultTravelers)) && Number(prefs.defaultTravelers) > 0
        ? Math.round(Number(prefs.defaultTravelers))
        : (user.travelPreferences?.defaultTravelers ?? 2),
      travelType: typeof prefs.travelType === 'string' && prefs.travelType.trim()
        ? prefs.travelType.trim().toLowerCase()
        : (user.travelPreferences?.travelType ?? 'solo'),
    };
  }
  if (Array.isArray(payload.wishlist)) {
    user.wishlist = payload.wishlist;
  }
  if (Array.isArray(payload.savedPlaces)) {
    user.savedPlaces = payload.savedPlaces;
  }

  await user.save();
  return formatUserResponse(user);
};

export const changeUserPassword = async (userId, { currentPassword, newPassword } = {}) => {
  if (!currentPassword || !newPassword) {
    throw createHttpError('Current password and new password are required', 400);
  }
  if (String(newPassword).length < 8) {
    throw createHttpError('New password must be at least 8 characters long', 400);
  }

  const user = await User.findById(userId).select('+password');
  if (!user) {
    throw createHttpError('User not found', 404);
  }

  const isMatch = await user.comparePassword(currentPassword);
  if (!isMatch) {
    throw createHttpError('Current password is incorrect', 401);
  }

  user.password = newPassword;
  await user.save();
  return { updated: true };
};

export const deactivateUserAccount = async (userId) => {
  const user = await User.findById(userId);
  if (!user) {
    throw createHttpError('User not found', 404);
  }

  const now = new Date();
  const deletionDate = new Date(now.getTime() + FIFTEEN_DAYS_MS);
  user.accountStatus = 'deactivated';
  user.deactivatedAt = now;
  user.deletionScheduledFor = deletionDate;
  await user.save();

  return {
    accountStatus: 'deactivated',
    deactivatedAt: now,
    deletionScheduledFor: deletionDate,
    gracePeriodDays: 15,
  };
};
