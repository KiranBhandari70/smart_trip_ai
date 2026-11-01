import jwt from 'jsonwebtoken';
import { config } from '../config/env.js';
import User from '../models/userModel.js';

export const protect = async (req, res, next) => {
  try {
    let token;
    if (
      req.headers.authorization &&
      req.headers.authorization.startsWith('Bearer')
    ) {
      token = req.headers.authorization.split(' ')[1];
    }

    if (!token) {
      return res.status(401).json({
        success: false,
        message: 'Unauthorized',
      });
    }

    const decoded = jwt.verify(token, config.jwtSecret);
    req.user = await User.findById(decoded.id);

    if (!req.user) {
      return res.status(401).json({
        success: false,
        message: 'Unauthorized',
      });
    }

    if (typeof next === 'function') {
      next();
    }
  } catch {
    return res.status(401).json({
      success: false,
      message: 'Invalid Token',
    });
  }
};
