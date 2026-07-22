import express from 'express';
import {register,login,getMe,sendOTP,verifyAndRegister,forgotPassword,resetPassword,googleLogin
} from '../controllers/authcontroller.js';

import { protect } from '../middlewares/authmiddleware.js';

const router = express.Router();

router.post('/send-otp', sendOTP);
router.post('/verify-otp', verifyAndRegister);
router.post('/register', register);
router.post('/forgot-password', forgotPassword);
router.post('/reset-password', resetPassword);
router.post('/google-login', googleLogin);

router.post('/login', login);

router.get('/me', protect, getMe);

export default router;