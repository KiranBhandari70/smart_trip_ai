// JWT authentication middleware for protecting private API routes in Smart Trip AI.
// It checks the Authorization Bearer token, verifies it, loads the logged-in user from MongoDB,
// and attaches that user object to req.user before allowing the request to continue.

import jwt from 'jsonwebtoken';
import { config } from '../config/env.js';
import User from '../models/userModel.js';

// Express middleware that blocks unauthenticated requests with HTTP 401 and passes valid users forward.
export const protect = async (req, res, next) => {
  try {
    // Extract the JWT string from the "Authorization: Bearer <token>" request header if present.
    let token;
    if (
      req.headers.authorization &&
      req.headers.authorization.startsWith('Bearer')
    ) {
      token = req.headers.authorization.split(' ')[1];
    }

    // Reject the request immediately if no Bearer token was sent by the client.
    if (!token) {
      return res.status(401).json({
        success: false,
        message: 'Unauthorized',
      });
    }

    // Verify the token signature and expiration using our server's JWT secret, then look up the user in MongoDB.
    const decoded = jwt.verify(token, config.jwtSecret);
    req.user = await User.findById(decoded.id);

    // Reject the request if the user account in the token no longer exists in the database.
    if (!req.user) {
      return res.status(401).json({
        success: false,
        message: 'Unauthorized',
      });
    }

    // Token and user are valid, so move on to the protected controller function.
    if (typeof next === 'function') {
      next();
    }
  } catch {
    // Catch expired or tampered JWT tokens and return a 401 Invalid Token error response.
    return res.status(401).json({
      success: false,
      message: 'Invalid Token',
    });
  }
};
