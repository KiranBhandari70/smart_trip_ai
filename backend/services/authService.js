// This service handles all user authentication and account management logic in Smart Trip AI.
// It covers sign-up with email OTP verification, login, Google sign-in, password resets,
// profile updates, and a 15-day grace period before deactivated accounts are permanently deleted.

import crypto from 'node:crypto';
import User from '../models/userModel.js';
import OTP from '../models/otpModel.js';
import Trip from '../models/tripModel.js';
import Conversation from '../models/conversationModel.js';
import generateToken from '../utils/generateToken.js';
import sendEmail from '../utils/sendEmail.js';

// Number of milliseconds in 15 days, used for the account deactivation grace window.
const FIFTEEN_DAYS_MS = 15 * 24 * 60 * 60 * 1000;
const EMAIL_REGEX = /^\S+@\S+\.\S+$/;

// Normalizes email and OTP strings so uppercase letters or accidental spaces never break verification.
export const normalizeEmail = (value) => String(value ?? '').trim().toLowerCase();
export const normalizeOtp = (value) => String(value ?? '').replace(/\s+/g, '').trim();
const generateSixDigitOtp = () => crypto.randomInt(100000, 1000000).toString();

// Helper that takes an error message and HTTP status code and returns an Error object for Express error middleware.
const createHttpError = (message, statusCode = 400) => {
  const error = new Error(message);
  error.statusCode = statusCode;
  return error;
};

// Helper that takes a Mongoose user document and optional extra fields, and returns a safe JSON object without exposing the password hash.
const formatUserResponse = (user, extra = {}) => ({
  id: user._id,
  _id: user._id,
  name: user.name,
  email: user.email,
  profilePicture: user.profilePicture || '',
  phone: user.phone || '',
  bio: user.bio || '',
  // Fall back to sensible default Nepal travel preferences if the user has not saved any yet.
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

// Finds any deactivated accounts whose 15-day grace period has expired and permanently deletes their trips, chats, and user record.
export const purgeExpiredDeactivatedAccounts = async () => {
  try {
    // Query users marked as deactivated whose scheduled deletion date has already passed.
    const expiredUsers = await User.find({
      accountStatus: 'deactivated',
      deletionScheduledFor: { $ne: null, $lte: new Date() },
    }).select('_id');

    // Delete all trips, conversations, and the user document for each expired account.
    for (const expired of expiredUsers) {
      await Trip.deleteMany({ userId: expired._id });
      await Conversation.deleteMany({ userId: expired._id });
      await User.deleteOne({ _id: expired._id });
    }
  } catch {
  }
};

// Checks a deactivated user during login: deletes the account if 15 days have passed, or reactivates it if within the grace period.
const handleDeactivatedUserOnLogin = async (user) => {
  // Active accounts do not need reactivation handling.
  if (user.accountStatus !== 'deactivated') return false;

  const now = new Date();
  const scheduled = user.deletionScheduledFor
    ? new Date(user.deletionScheduledFor)
    : new Date(new Date(user.deactivatedAt || now).getTime() + FIFTEEN_DAYS_MS);

  // If the 15-day window is over, wipe the user's data and reject the login with HTTP 410 Gone.
  if (now >= scheduled) {
    await Trip.deleteMany({ userId: user._id });
    await Conversation.deleteMany({ userId: user._id });
    await User.deleteOne({ _id: user._id });
    throw createHttpError(
      'Your account was deactivated for more than 15 days without login and has been permanently deleted.',
      410,
    );
  }

  // Otherwise restore the account back to active status and clear the deletion timer.
  user.accountStatus = 'active';
  user.deactivatedAt = null;
  user.deletionScheduledFor = null;
  await user.save();
  return true;
};

// Generates a 6-digit OTP for a new user registration, saves it in MongoDB, and emails it to the user.
export const sendRegistrationOTP = async ({ name, email } = {}, deps = {}) => {
  const userModel = deps.userModel || User;
  const otpModel = deps.otpModel || OTP;
  const emailSender = deps.sendEmail || sendEmail;
  const purgeFn = deps.purgeExpiredDeactivatedAccounts || purgeExpiredDeactivatedAccounts;

  const cleanName = String(name ?? '').trim();
  const cleanEmail = normalizeEmail(email);

  if (cleanName.length < 3) {
    throw createHttpError('Name must be at least 3 characters long', 400);
  }
  if (!EMAIL_REGEX.test(cleanEmail)) {
    throw createHttpError('Please enter a valid email address', 400);
  }

  // Clean up expired accounts first so an old deleted email can register again.
  await purgeFn();
  const existingUser = await userModel.findOne({ email: cleanEmail });
  if (existingUser) {
    throw createHttpError('Email already exists', 400);
  }

  // Create a cryptographically random 6-digit verification code and upsert it for this normalized email.
  const otp = generateSixDigitOtp();

  await otpModel.findOneAndUpdate(
    { email: cleanEmail },
    { email: cleanEmail, otp, createdAt: new Date() },
    { upsert: true, new: true, setDefaultsOnInsert: true }
  );

  // Send the verification code by email and return HTTP 502 if the mail server fails.
  try {
    await emailSender({
      email: cleanEmail,
      subject: 'Smart Trip AI - Verification Code',
      message: `Hello ${cleanName}, your verification code is ${otp}. It expires in 5 minutes.`,
      html: `<h3>Welcome to Smart Trip AI</h3><p>Hello ${cleanName},</p><p>Your verification code is: <b>${otp}</b></p><p>This code expires in 5 minutes.</p>`,
    });
  } catch (error) {
    console.error('Email Error:', error);
    const msg =
      error?.code === 'SMTP_BLOCKED_ON_RENDER' || error?.code === 'EMAIL_TRANSPORT_ERROR'
        ? error.message
        : 'Failed to send verification email';
    throw createHttpError(msg, 502);
  }
};

// Checks that an email belongs to a registered user, generates a 6-digit reset OTP, and emails it to them.
export const sendPasswordResetOTP = async ({ email } = {}, deps = {}) => {
  const userModel = deps.userModel || User;
  const otpModel = deps.otpModel || OTP;
  const emailSender = deps.sendEmail || sendEmail;
  const purgeFn = deps.purgeExpiredDeactivatedAccounts || purgeExpiredDeactivatedAccounts;

  const cleanEmail = normalizeEmail(email);
  if (!EMAIL_REGEX.test(cleanEmail)) {
    throw createHttpError('Please enter a valid email address', 400);
  }

  await purgeFn();
  const user = await userModel.findOne({ email: cleanEmail });
  if (!user) {
    throw createHttpError('No user found with this email', 404);
  }

  // Generate a fresh 6-digit OTP and store it in the OTP collection with the current timestamp.
  const otp = generateSixDigitOtp();

  await otpModel.findOneAndUpdate(
    { email: cleanEmail },
    { email: cleanEmail, otp, createdAt: new Date() },
    { upsert: true, new: true, setDefaultsOnInsert: true }
  );

  // Email the password reset OTP to the user.
  try {
    await emailSender({
      email: cleanEmail,
      subject: 'Smart Trip AI - Password Reset Code',
      message: `Your password reset code is ${otp}. It expires in 5 minutes.`,
      html: `<h3>Password Reset</h3><p>Your password reset code is: <b>${otp}</b></p><p>This code expires in 5 minutes.</p>`,
    });
  } catch (error) {
    console.error('Email Error:', error);
    const msg =
      error?.code === 'SMTP_BLOCKED_ON_RENDER' || error?.code === 'EMAIL_TRANSPORT_ERROR'
        ? error.message
        : 'Failed to send reset email';
    throw createHttpError(msg, 502);
  }
};

// Verifies the user's OTP code and updates their account with the new password, which the User model hashes before saving.
export const resetPasswordWithOTP = async ({ email, otp, password } = {}, deps = {}) => {
  const userModel = deps.userModel || User;
  const otpModel = deps.otpModel || OTP;

  const cleanEmail = normalizeEmail(email);
  const cleanOtp = normalizeOtp(otp);

  if (!cleanEmail || !cleanOtp) {
    throw createHttpError('Email and verification code are required', 400);
  }
  if (!password || String(password).length < 8) {
    throw createHttpError('Password must be at least 8 characters long', 400);
  }

  const otpRecord = await otpModel.findOne({ email: cleanEmail, otp: cleanOtp });

  if (!otpRecord) {
    throw createHttpError('Invalid or expired OTP', 400);
  }

  const user = await userModel.findOne({ email: cleanEmail });
  if (!user) {
    throw createHttpError('User not found', 404);
  }

  // Assign the new plain password (hashed automatically by userModel pre-save hook) and remove the used OTP.
  user.password = password;
  await user.save();

  await otpModel.deleteOne({ _id: otpRecord._id });
};

// Checks the registration OTP, creates a verified user account with a hashed password, and returns a JWT login token.
export const verifyOTPAndRegister = async ({ name, email, password, otp } = {}, deps = {}) => {
  const userModel = deps.userModel || User;
  const otpModel = deps.otpModel || OTP;
  const tokenGenerator = deps.generateToken || generateToken;

  const cleanName = String(name ?? '').trim();
  const cleanEmail = normalizeEmail(email);
  const cleanOtp = normalizeOtp(otp);

  if (!cleanEmail || !cleanOtp) {
    throw createHttpError('Email and OTP are required', 400);
  }
  if (cleanName.length < 3) {
    throw createHttpError('Name must be at least 3 characters long', 400);
  }
  if (!password || String(password).length < 8) {
    throw createHttpError('Password must be at least 8 characters long', 400);
  }

  const otpRecord = await otpModel.findOne({ email: cleanEmail, otp: cleanOtp });

  if (!otpRecord) {
    throw createHttpError('Invalid or expired OTP', 400);
  }

  const existingUser = await userModel.findOne({ email: cleanEmail });
  if (existingUser) {
    await otpModel.deleteOne({ _id: otpRecord._id });
    throw createHttpError('Email already exists', 400);
  }

  // Create the verified user in MongoDB; password hashing runs inside the User schema hook.
  const user = await userModel.create({
    name: cleanName,
    email: cleanEmail,
    password,
    isVerified: true,
  });

  // Remove the used OTP record and issue a signed JWT token for immediate sign-in.
  await otpModel.deleteOne({ _id: otpRecord._id });

  const token = tokenGenerator(user._id);

  return {
    token,
    user: formatUserResponse(user),
  };
};

// Registers a new user directly with name, email, and password, then returns a signed JWT token and formatted profile.
export const register = async ({ name, email, password } = {}) => {
  const cleanName = String(name ?? '').trim();
  const cleanEmail = normalizeEmail(email);

  await purgeExpiredDeactivatedAccounts();
  const existingUser = await User.findOne({ email: cleanEmail });

  if (existingUser) {
    throw createHttpError('Email already exists', 400);
  }

  // Save the new user record (password is hashed automatically) and generate their auth token.
  const user = await User.create({
    name: cleanName,
    email: cleanEmail,
    password,
  });

  const token = generateToken(user._id);

  return {
    token,
    user: formatUserResponse(user),
  };
};

// Signs in or auto-registers a user via Google OAuth email, reactivating their account if needed, and returns a JWT token.
export const googleLogin = async ({ name, email } = {}) => {
  const cleanEmail = normalizeEmail(email);
  if (!cleanEmail) {
    throw createHttpError('Email is required for Google login', 400);
  }
  await purgeExpiredDeactivatedAccounts();
  let user = await User.findOne({ email: cleanEmail });
  let reactivated = false;

  // If this Google email has never signed in before, create a verified account with a strong random placeholder password.
  if (!user) {
    const rawName = String(name ?? '').trim() || cleanEmail.split('@')[0];
    const validName = rawName.length >= 3 ? rawName : `${rawName} Traveler`.trim();
    user = await User.create({
      name: validName,
      email: cleanEmail,
      password: crypto.randomBytes(16).toString('hex'),
      isVerified: true,
    });
  } else {
    // If the user previously deactivated their account, check the 15-day grace period and reactivate if eligible.
    reactivated = await handleDeactivatedUserOnLogin(user);
  }

  const token = generateToken(user._id);

  return {
    token,
    reactivated,
    user: formatUserResponse(user, { reactivated }),
  };
};

// Authenticates a user with email and password, checks bcrypt password match, handles reactivation, and returns a JWT token.
export const login = async ({ email, password } = {}) => {
  const cleanEmail = normalizeEmail(email);
  if (!cleanEmail || !password) {
    throw createHttpError('Email and password are required', 400);
  }
  await purgeExpiredDeactivatedAccounts();
  // Explicitly include the hashed password field so comparePassword can verify the login attempt.
  const user = await User.findOne({ email: cleanEmail }).select('+password');

  if (!user) {
    throw createHttpError('Invalid credentials', 401);
  }

  const match = await user.comparePassword(password);

  if (!match) {
    throw createHttpError('Invalid credentials', 401);
  }

  // Reactivate the account if it was deactivated within the last 15 days, then issue a JWT token.
  const reactivated = await handleDeactivatedUserOnLogin(user);
  const token = generateToken(user._id);

  return {
    token,
    reactivated,
    user: formatUserResponse(user, { reactivated }),
  };
};

// Updates a user's profile details, saved places, wishlist, and default travel preferences, then returns the updated user object.
export const updateUserProfile = async (userId, payload = {}) => {
  const user = await User.findById(userId);
  if (!user) {
    throw createHttpError('User not found', 404);
  }

  // Sanitize and apply basic profile fields such as name, phone, short bio, and profile picture URL.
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
  // Merge and validate default travel preferences while preserving existing values for omitted fields.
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

// Verifies the user's current password and updates their account with a new password of at least 8 characters.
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

  // Confirm the current password matches before saving the new password.
  const isMatch = await user.comparePassword(currentPassword);
  if (!isMatch) {
    throw createHttpError('Current password is incorrect', 401);
  }

  user.password = newPassword;
  await user.save();
  return { updated: true };
};

// Marks a user account as deactivated and schedules permanent deletion 15 days in the future unless they log back in.
export const deactivateUserAccount = async (userId) => {
  const user = await User.findById(userId);
  if (!user) {
    throw createHttpError('User not found', 404);
  }

  // Record the deactivation timestamp and set the 15-day deletion deadline.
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
