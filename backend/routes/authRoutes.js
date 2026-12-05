// Express route definitions for user authentication and account management under /api/auth.
// This file maps public login/registration/OTP endpoints and JWT-protected profile endpoints to authController actions.

import express from 'express';
import {
  register,
  login,
  getMe,
  sendOTP,
  verifyAndRegister,
  forgotPassword,
  resetPassword,
  googleLogin,
  updateProfile,
  changePassword,
  deactivateAccount,
} from '../controllers/authController.js';
import { protect } from '../middlewares/authMiddleware.js';

// Create an Express router instance for authentication endpoints.
const router = express.Router();

// Public OTP registration routes: send an email verification code, verify it to create an account, or register directly.
router.post('/send-otp', sendOTP);
router.post('/verify-otp', verifyAndRegister);
router.post('/register', register);

// Public password recovery and sign-in routes: request reset OTP, set a new password, sign in with Google, or log in with email.
router.post('/forgot-password', forgotPassword);
router.post('/reset-password', resetPassword);
router.post('/google-login', googleLogin);
router.post('/login', login);

// Authenticated account routes protected by JWT middleware: fetch current user, edit profile, change password, or deactivate account.
router.get('/me', protect, getMe);
router.put('/profile', protect, updateProfile);
router.put('/change-password', protect, changePassword);
router.post('/deactivate-account', protect, deactivateAccount);

export default router;
