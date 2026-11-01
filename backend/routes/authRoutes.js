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

const router = express.Router();

router.post('/send-otp', sendOTP);
router.post('/verify-otp', verifyAndRegister);
router.post('/register', register);
router.post('/forgot-password', forgotPassword);
router.post('/reset-password', resetPassword);
router.post('/google-login', googleLogin);
router.post('/login', login);

router.get('/me', protect, getMe);
router.put('/profile', protect, updateProfile);
router.put('/change-password', protect, changePassword);
router.post('/deactivate-account', protect, deactivateAccount);

export default router;
