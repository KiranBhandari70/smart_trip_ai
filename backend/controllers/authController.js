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

export const googleLogin = async (req, res, next) => {
  try {
    const data = await googleLoginService(req.body);
    res.status(200).json({
      success: true,
      message: data.reactivated
        ? 'Welcome back! Your account has been reactivated.'
        : 'Google login successful',
      data,
    });
  } catch (error) {
    next(error);
  }
};

export const forgotPassword = async (req, res, next) => {
  try {
    await sendPasswordResetOTP(req.body);
    res.status(200).json({
      success: true,
      message: 'Password reset code sent to email',
    });
  } catch (error) {
    next(error);
  }
};

export const resetPassword = async (req, res, next) => {
  try {
    await resetPasswordWithOTP(req.body);
    res.status(200).json({
      success: true,
      message: 'Password reset successful',
    });
  } catch (error) {
    next(error);
  }
};

export const sendOTP = async (req, res, next) => {
  try {
    await sendRegistrationOTP(req.body);
    res.status(200).json({
      success: true,
      message: 'Verification code sent to email',
    });
  } catch (error) {
    next(error);
  }
};

export const verifyAndRegister = async (req, res, next) => {
  try {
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

export const register = async (req, res, next) => {
  try {
    const user = await registerUser(req.body);

    res.status(201).json({
      success: true,
      message: 'User registered successfully',
      data: user,
    });
  } catch (error) {
    if (typeof next === 'function') {
      next(error);
    } else {
      res.status(500).json({ success: false, message: error.message });
    }
  }
};

export const login = async (req, res, next) => {
  try {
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

export const getMe = async (req, res) => {
  res.status(200).json({
    success: true,
    data: req.user,
  });
};

export const updateProfile = async (req, res, next) => {
  try {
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

export const changePassword = async (req, res, next) => {
  try {
    await changeUserPassword(req.user._id || req.user.id, req.body);
    res.status(200).json({
      success: true,
      message: 'Password updated successfully',
    });
  } catch (error) {
    next(error);
  }
};

export const deactivateAccount = async (req, res, next) => {
  try {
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
