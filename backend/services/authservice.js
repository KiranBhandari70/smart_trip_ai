import User from '../models/usermodel.js';
import OTP from '../models/otpmodel.js';
import generateToken from '../utils/generateToken.js';
import sendEmail from '../utils/sendEmail.js';

export const sendRegistrationOTP = async ({ name, email }) => {
  const existingUser = await User.findOne({ email });
  if (existingUser) {
    throw new Error('Email already exists');
  }

  // Generate 6-digit OTP
  const otp = Math.floor(100000 + Math.random() * 900000).toString();

  // Save to DB
  await OTP.findOneAndUpdate(
    { email },
    { otp, createdAt: Date.now() },
    { upsert: true, new: true }
  );

  // Send Email
  try {
    await sendEmail({
      email,
      subject: 'Smart Trip AI - Verification Code',
      message: `Hello ${name}, your verification code is ${otp}. It expires in 3 minutes.`,
      html: `<h3>Welcome to Smart Trip AI</h3><p>Hello ${name},</p><p>Your verification code is: <b>${otp}</b></p><p>This code expires in 10 minutes.</p>`,
    });
  } catch (error) {
    console.error('Email Error:', error);
    throw new Error('Failed to send verification email');
  }
};

export const sendPasswordResetOTP = async ({ email }) => {
  const user = await User.findOne({ email });
  if (!user) {
    throw new Error('No user found with this email');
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
      message: `Your password reset code is ${otp}. It expires in 3 minutes.`,
      html: `<h3>Password Reset</h3><p>Your password reset code is: <b>${otp}</b></p><p>This code expires in 10 minutes.</p>`,
    });
  } catch (error) {
    console.error('Email Error:', error);
    throw new Error('Failed to send reset email');
  }
};

export const resetPasswordWithOTP = async ({ email, otp, password }) => {
  const otpRecord = await OTP.findOne({ email, otp });

  if (!otpRecord) {
    throw new Error('Invalid or expired OTP');
  }

  const user = await User.findOne({ email });
  if (!user) {
    throw new Error('User not found');
  }

  user.password = password;
  await user.save();

  await OTP.deleteOne({ _id: otpRecord._id });
};

export const verifyOTPAndRegister = async ({ name, email, password, otp }) => {
  const otpRecord = await OTP.findOne({ email, otp });

  if (!otpRecord) {
    throw new Error('Invalid or expired OTP');
  }

  const user = await User.create({
    name,
    email,
    password,
    isVerified: true,
  });

  // Remove OTP record after successful registration
  await OTP.deleteOne({ _id: otpRecord._id });

  return {
    id: user._id,
    name: user.name,
    email: user.email,
  };
};

export const register = async ({ name, email, password }) => {
// ... existing register code kept for backward compatibility or direct use if needed

  const existingUser = await User.findOne({ email });

  if (existingUser) {
    throw new Error('Email already exists');
  }

  const user = await User.create({
    name,
    email,
    password,
  });

  return {
    id: user._id,
    name: user.name,
    email: user.email,
  };
};

export const googleLogin = async ({ name, email, googleId }) => {
  let user = await User.findOne({ email });

  if (!user) {
    // Create new user if they don't exist
    user = await User.create({
      name,
      email,
      password: Math.random().toString(36).slice(-10), // Random password
      isVerified: true,
    });
  }

  const token = generateToken(user._id);

  return {
    token,
    user: {
      id: user._id,
      name: user.name,
      email: user.email,
    },
  };
};

export const login = async ({ email, password }) => {

  const user = await User.findOne({ email }).select('+password');

  if (!user) {
    throw new Error('Invalid credentials');
  }

  const match = await user.comparePassword(password);

  if (!match) {
    throw new Error('Invalid credentials');
  }

  const token = generateToken(user._id);

  return {
    token,
    user: {
      id: user._id,
      name: user.name,
      email: user.email,
    },
  };
};