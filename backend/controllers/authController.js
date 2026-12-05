// Express controller functions for user authentication and profile management in Smart Trip AI.
// Each handler receives an HTTP request, delegates business logic to authService, and returns a JSON response.

import {
  register as registerUser,
  login as loginUser,
  sendRegistrationOTP,
  verifyOTPAndRegister,
  sendPasswordResetOTP,
  resetPasswordWithOTP,
  googleLogin as googleLoginService,
  updateUserProfile,
  changeUserPassword,
  deactivateUserAccount,
} from '../services/authService.js';

// Handles POST /api/auth/google-login: verifies a Google Sign-In payload, signs in or creates the user,
// restores any deactivated account, and returns user info with a JWT token.
export const googleLogin = async (req, res, next) => {
  try {
    // Pass the Google ID token/profile body to authService and check whether a deactivated account was restored.
    const data = await googleLoginService(req.body);
    res.status(200).json({
      success: true,
      message: data.reactivated
        ? 'Welcome back! Your account has been reactivated.'
        : 'Google login successful',
      data,
    });
  } catch (error) {
    // Forward any authentication error to the centralized Express error middleware.
    next(error);
  }
};

// Handles POST /api/auth/forgot-password: generates a 6-digit password reset OTP and emails it to the user.
export const forgotPassword = async (req, res, next) => {
  try {
    // Validate the email and send the temporary reset code through Nodemailer.
    await sendPasswordResetOTP(req.body);
    res.status(200).json({
      success: true,
      message: 'Password reset code sent to email',
    });
  } catch (error) {
    next(error);
  }
};

// Handles POST /api/auth/reset-password: verifies the emailed OTP code and saves the user's new hashed password.
export const resetPassword = async (req, res, next) => {
  try {
    // Check OTP validity in MongoDB and update the account password.
    await resetPasswordWithOTP(req.body);
    res.status(200).json({
      success: true,
      message: 'Password reset successful',
    });
  } catch (error) {
    next(error);
  }
};

// Handles POST /api/auth/send-otp: sends a 6-digit email verification code before new user registration.
export const sendOTP = async (req, res, next) => {
  try {
    // Ensure the email is not already registered, store a 5-minute OTP in MongoDB, and send it by email.
    await sendRegistrationOTP(req.body);
    res.status(200).json({
      success: true,
      message: 'Verification code sent to email',
    });
  } catch (error) {
    next(error);
  }
};

// Handles POST /api/auth/verify-otp: checks the registration OTP, creates the verified user in MongoDB, and returns a JWT.
export const verifyAndRegister = async (req, res, next) => {
  try {
    // Match the submitted OTP against MongoDB and persist the new verified user record.
    const user = await verifyOTPAndRegister(req.body);
    res.status(201).json({
      success: true,
      message: 'User registered successfully',
      data: user,
    });
  } catch (error) {
    next(error);
  }
};

// Handles POST /api/auth/register: creates a new user account directly from name, email, and password and returns a JWT.
export const register = async (req, res, next) => {
  try {
    // Validate input fields, hash the password via the User model, and return the created user profile.
    const user = await registerUser(req.body);

    res.status(201).json({
      success: true,
      message: 'User registered successfully',
      data: user,
    });
  } catch (error) {
    // Pass errors to Express error middleware when available, or return a 500 JSON fallback in direct unit calls.
    if (typeof next === 'function') {
      next(error);
    } else {
      res.status(500).json({ success: false, message: error.message });
    }
  }
};

// Handles POST /api/auth/login: checks email and password, restores deactivated accounts within the 15-day window, and returns a JWT.
export const login = async (req, res, next) => {
  try {
    // Authenticate credentials in authService and send back user details plus signed JWT token.
    const data = await loginUser(req.body);

    res.status(200).json({
      success: true,
      message: data.reactivated
        ? 'Welcome back! Your deactivated account has been restored.'
        : 'Login successful',
      data,
    });
  } catch (error) {
    if (typeof next === 'function') {
      next(error);
    } else {
      res.status(500).json({ success: false, message: error.message });
    }
  }
};

// Handles GET /api/auth/me: returns the currently authenticated user profile attached to req.user by authMiddleware.
export const getMe = async (req, res) => {
  res.status(200).json({
    success: true,
    data: req.user,
  });
};

// Handles PUT /api/auth/profile: updates editable user fields such as name, bio, phone, avatar, wishlists, and travel preferences.
export const updateProfile = async (req, res, next) => {
  try {
    // Apply profile updates in MongoDB for the logged-in user ID and return the refreshed user object.
    const updatedUser = await updateUserProfile(req.user._id || req.user.id, req.body);
    res.status(200).json({
      success: true,
      message: 'Profile updated successfully',
      data: updatedUser,
    });
  } catch (error) {
    next(error);
  }
};

// Handles PUT /api/auth/change-password: verifies the current password and saves a newly hashed password for the logged-in user.
export const changePassword = async (req, res, next) => {
  try {
    // Check old password and persist the new password in MongoDB.
    await changeUserPassword(req.user._id || req.user.id, req.body);
    res.status(200).json({
      success: true,
      message: 'Password updated successfully',
    });
  } catch (error) {
    next(error);
  }
};

// Handles POST /api/auth/deactivate-account: marks the user's account as deactivated and schedules deletion after 15 days.
export const deactivateAccount = async (req, res, next) => {
  try {
    // Soft-deactivate the account so logging back in within 15 days can still restore all user data.
    const result = await deactivateUserAccount(req.user._id || req.user.id);
    res.status(200).json({
      success: true,
      message:
        'Your account has been deactivated for 15 days. Log in within 15 days to restore it, or it will be permanently deleted automatically.',
      data: result,
    });
  } catch (error) {
    next(error);
  }
};
