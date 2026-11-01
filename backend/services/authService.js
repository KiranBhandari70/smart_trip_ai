import User from '../models/userModel.js';
import OTP from '../models/otpModel.js';
import generateToken from '../utils/generateToken.js';
import sendEmail from '../utils/sendEmail.js';

const createHttpError = (message, statusCode = 400) => {
  const error = new Error(message);
  error.statusCode = statusCode;
  return error;
};

export const sendRegistrationOTP = async ({ name, email }) => {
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
    user: {
      id: user._id,
      name: user.name,
      email: user.email,
    },
  };
};

export const register = async ({ name, email, password }) => {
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
    user: {
      id: user._id,
      name: user.name,
      email: user.email,
    },
  };
};

export const googleLogin = async ({ name, email }) => {
  if (!email) {
    throw createHttpError('Email is required for Google login', 400);
  }
  let user = await User.findOne({ email });

  if (!user) {
    user = await User.create({
      name: name || email.split('@')[0],
      email,
      password: Math.random().toString(36).slice(-10),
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
    throw createHttpError('Invalid credentials', 401);
  }

  const match = await user.comparePassword(password);

  if (!match) {
    throw createHttpError('Invalid credentials', 401);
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
