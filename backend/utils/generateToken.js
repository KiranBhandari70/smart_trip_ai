// Utility helper for creating signed JSON Web Tokens (JWT) in Smart Trip AI.
// Issued upon successful login or registration so the mobile app can authenticate future API requests.

import jwt from 'jsonwebtoken';
import { config } from '../config/env.js';

// Signs a JWT containing the MongoDB user ID (`id`) using our secret key and configured expiration window (default 7 days).
const generateToken = (id) => {
  return jwt.sign(
    { id },
    config.jwtSecret,
    {
      expiresIn: config.jwtExpiresIn || '7d',
    }
  );
};

export default generateToken;
