// Outbound email utility for the Smart Trip AI backend.
// Supports HTTPS-based email transports over port 443 (Google Apps Script webhook relay, Brevo API, Resend API)
// so OTP delivery works on cloud hosts like Render Free Tier that block outbound SMTP ports 25/465/587,
// while seamlessly falling back to Nodemailer SMTP with bounded timeouts for local and VPS deployments.

import axios from 'axios';
import nodemailer from 'nodemailer';
import { config } from '../config/env.js';

// Sends an email via the first configured and working transport (HTTPS Webhook -> Brevo -> Resend -> SMTP).
const sendEmail = async (options = {}, deps = {}) => {
  const emailConfig = deps.emailConfig || config;
  const httpPost = deps.httpPost || axios.post;
  const transportFactory = deps.transportFactory || nodemailer.createTransport;
  const env = deps.env || process.env;

  const recipient = String(options.email || '').trim();
  if (!recipient) {
    throw new Error('Recipient email address is required.');
  }

  const fromName = emailConfig.emailFromName || 'Smart Trip AI';
  const fromAddress = emailConfig.emailFrom || emailConfig.emailUser || 'noreply@smarttripai.com';
  const errors = [];

  // 1. HTTPS Webhook / Google Apps Script Relay (port 443 - works on Render Free Tier with Gmail).
  if (emailConfig.emailWebhookUrl) {
    try {
      const response = await httpPost(
        emailConfig.emailWebhookUrl,
        {
          to: recipient,
          subject: options.subject,
          text: options.message,
          html: options.html,
          fromName,
          ...(emailConfig.emailWebhookSecret ? { secret: emailConfig.emailWebhookSecret } : {}),
        },
        {
          timeout: 15000,
          headers: { 'Content-Type': 'application/json' },
        },
      );
      if (response?.data?.ok === false || response?.data?.success === false) {
        throw new Error(response?.data?.error || response?.data?.message || 'Webhook relay rejected email');
      }
      return { provider: 'webhook' };
    } catch (err) {
      errors.push(`webhook: ${err.message}`);
    }
  }

  // 2. Brevo Transactional Email HTTPS API (port 443).
  if (emailConfig.brevoApiKey) {
    try {
      await httpPost(
        'https://api.brevo.com/v3/smtp/email',
        {
          sender: { name: fromName, email: fromAddress },
          to: [{ email: recipient }],
          subject: options.subject,
          htmlContent: options.html || `<p>${options.message || ''}</p>`,
          textContent: options.message,
        },
        {
          timeout: 15000,
          headers: {
            'api-key': emailConfig.brevoApiKey,
            'Content-Type': 'application/json',
            accept: 'application/json',
          },
        },
      );
      return { provider: 'brevo' };
    } catch (err) {
      errors.push(`brevo: ${err.response?.data?.message || err.message}`);
    }
  }

  // 3. Resend HTTPS Email API (port 443).
  if (emailConfig.resendApiKey) {
    try {
      const resendFrom = emailConfig.emailFrom || 'onboarding@resend.dev';
      await httpPost(
        'https://api.resend.com/emails',
        {
          from: `${fromName} <${resendFrom}>`,
          to: [recipient],
          subject: options.subject,
          html: options.html || `<p>${options.message || ''}</p>`,
          text: options.message,
        },
        {
          timeout: 15000,
          headers: {
            Authorization: `Bearer ${emailConfig.resendApiKey}`,
            'Content-Type': 'application/json',
          },
        },
      );
      return { provider: 'resend' };
    } catch (err) {
      errors.push(`resend: ${err.response?.data?.message || err.message}`);
    }
  }

  // 4. Nodemailer SMTP transport with bounded connection/socket timeouts so blocked ports fail fast.
  if (emailConfig.emailHost && emailConfig.emailUser && emailConfig.emailPassword) {
    const port = Number(emailConfig.emailPort) || 587;
    const secure = Boolean(emailConfig.emailSecure) || port === 465;
    try {
      const transporter = transportFactory({
        host: emailConfig.emailHost,
        port,
        secure,
        auth: {
          user: emailConfig.emailUser,
          pass: emailConfig.emailPassword,
        },
        connectionTimeout: 12000,
        greetingTimeout: 10000,
        socketTimeout: 15000,
      });

      await transporter.sendMail({
        from: `"${fromName}" <${emailConfig.emailUser}>`,
        to: recipient,
        subject: options.subject,
        text: options.message,
        html: options.html,
      });
      return { provider: 'smtp' };
    } catch (err) {
      const isTimeoutOrBlocked =
        err?.code === 'ETIMEDOUT' ||
        err?.code === 'ECONNREFUSED' ||
        err?.code === 'ESOCKET' ||
        /timeout/i.test(String(err?.message || ''));
      if (env.RENDER && isTimeoutOrBlocked) {
        console.error(
          `[email] Outbound SMTP (${emailConfig.emailHost}:${port}) timed out on Render. ` +
          'Render Free Web Services block outbound SMTP ports 25/465/587. ' +
          'Set EMAIL_WEBHOOK_URL (see backend/scripts/googleAppsScriptEmailRelay.gs) or BREVO_API_KEY to send OTP emails over HTTPS port 443.',
        );
        const renderErr = new Error(
          'Email delivery timed out because cloud SMTP ports are blocked. Configure EMAIL_WEBHOOK_URL or BREVO_API_KEY on Render.',
        );
        renderErr.code = 'SMTP_BLOCKED_ON_RENDER';
        throw renderErr;
      }
      errors.push(`smtp: ${err.message}`);
    }
  }

  throw new Error(
    errors.length > 0
      ? `Email delivery failed (${errors.join('; ')})`
      : 'No outbound email transport is configured.',
  );
};

export default sendEmail;
