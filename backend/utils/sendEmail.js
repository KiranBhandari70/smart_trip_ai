// Outbound email utility for the Smart Trip AI backend using Nodemailer.
// Sends transactional emails such as 6-digit registration OTPs and password reset codes via SMTP.

import nodemailer from 'nodemailer';
import { config } from '../config/env.js';

// Creates an SMTP mail transporter from environment credentials and sends an email to the requested recipient.
const sendEmail = async (options) => {
  // Configure the Nodemailer SMTP client with our mail server host, port, and login credentials.
  const transporter = nodemailer.createTransport({
    host: config.emailHost,
    port: config.emailPort,
    auth: {
      user: config.emailUser,
      pass: config.emailPassword,
    },
  });

  // Build the email envelope with sender display name, recipient address, subject line, plain text, and HTML body.
  const mailOptions = {
    from: `"Smart Trip AI" <${config.emailUser}>`,
    to: options.email,
    subject: options.subject,
    text: options.message,
    html: options.html,
  };

  // Dispatch the email asynchronously through the SMTP server.
  await transporter.sendMail(mailOptions);
};

export default sendEmail;
