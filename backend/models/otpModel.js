// Mongoose data model for temporary one-time passwords (OTPs) in Smart Trip AI.
// Used during email registration verification and forgot-password recovery, with automatic MongoDB expiry.

import mongoose from 'mongoose';

// Schema storing an email address, its 6-digit OTP code, and a 5-minute (300-second) TTL expiration timer.
const otpSchema = new mongoose.Schema({
  // Target user email address that requested the verification or password-reset code.
  email: {
    type: String,
    required: true,
  },
  // Generated one-time verification code sent to the user's inbox.
  otp: {
    type: String,
    required: true,
  },
  // Timestamp with MongoDB TTL index (`expires: 300`) so expired OTP documents are automatically deleted after 5 minutes.
  createdAt: {
    type: Date,
    default: Date.now,
    expires: 300,
  },
});

// Compile and export the OTP model for authentication services.
const OTP = mongoose.model('OTP', otpSchema);
export default OTP;
