import jwt from 'jsonwebtoken';
import { config } from '../config/env.js';


const generateToken = (id) => {
  return jwt.sign(
    { id },
    config.jwtSecret,
    {
      expiresIn: '1d',
    }
  );
};

export default generateToken;