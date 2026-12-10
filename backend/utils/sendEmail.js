// Outbound email utility for the Smart Trip AI backend.
// Supports HTTPS-based email transports over port 443 (Google Apps Script webhook relay, Brevo API, Resend API)
// so OTP delivery works on cloud hosts like Render Free Tier that block outbound SMTP ports 25/465/587,
// while seamlessly falling back to Nodemailer SMTP with bounded timeouts for local and VPS deployments.

import axios from 'axios';
import nodemailer from 'nodemailer';
import { config, resolveEmailWebhookUrl } from '../config/env.js';

const createConfigError = (message, code = 'EMAIL_TRANSPORT_ERROR') => {
  const err = new Error(message);
  err.code = code;
  return err;
};

// Detects HTML responses returned by misconfigured Google Apps Script Web Apps (e.g. "Who has access" != "Anyone").
const inspectWebhookResponseData = (data) => {
  if (data && typeof data === 'object') {
    if (data.ok === false || data.success === false) {
      throw new Error(data.error || data.message || 'Webhook relay rejected email');
    }
    return;
  }
  if (typeof data === 'string') {
    const trimmed = data.trim();
    if (/^<!doctype html|^<html/i.test(trimmed)) {
      if (/accounts\.google\.com|ServiceLogin|Sign in/i.test(trimmed)) {
        throw new Error(
          'Google Apps Script Web App returned a Sign-In page. Redeploy with "Who has access" set to "Anyone".',
        );
      }
      if (/script function not found:\s*doPost/i.test(trimmed)) {
        throw new Error(
          'Google Apps Script could not find doPost(). Save Code.gs and create a New deployment.',
        );
      }
      throw new Error(
        'Google Apps Script returned an HTML error page instead of JSON. Check Web App URL (/exec) and "Anyone" access.',
      );
    }
    try {
      const parsed = JSON.parse(trimmed);
      if (parsed?.ok === false || parsed?.success === false) {
        throw new Error(parsed.error || parsed.message || 'Webhook relay rejected email');
      }
    } catch (parseErr) {
      if (parseErr.message && parseErr.message !== 'Webhook relay rejected email' && !/JSON/i.test(parseErr.message)) {
        throw parseErr;
      }
    }
  }
};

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
  const webhookUrl = resolveEmailWebhookUrl(emailConfig.emailWebhookUrl);
  const errors = [];

  // 1. HTTPS Webhook / Google Apps Script Relay (port 443 - works on Render Free Tier with Gmail).
  if (webhookUrl) {
    try {
      const response = await httpPost(
        webhookUrl,
        {
          to: recipient,
          subject: options.subject,
          text: options.message,
          html: options.html,
          fromName,
          ...(emailConfig.emailWebhookSecret ? { secret: emailConfig.emailWebhookSecret } : {}),
        },
        {
          timeout: 20000,
          headers: { 'Content-Type': 'application/json' },
        },
      );
      inspectWebhookResponseData(response?.data);
      return { provider: 'webhook' };
    } catch (err) {
      const detail = err.response?.status
        ? `HTTP ${err.response.status} (${err.message})`
        : err.message;
      console.error(`[email] EMAIL_WEBHOOK_URL delivery failed: ${detail}`);
      errors.push(`webhook: ${detail}`);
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
      const detail = err.response?.data?.message || err.message;
      console.error(`[email] BREVO_API_KEY delivery failed: ${detail}`);
      errors.push(`brevo: ${detail}`);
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
      const detail = err.response?.data?.message || err.message;
      console.error(`[email] RESEND_API_KEY delivery failed: ${detail}`);
      errors.push(`resend: ${detail}`);
    }
  }

  // On Render Free Tier, if an HTTPS email transport was configured and failed, surface its exact error immediately
  // rather than waiting 12s on blocked outbound SMTP port 587 and hiding the real webhook/API error.
  if (env.RENDER && errors.length > 0) {
    throw createConfigError(
      `HTTPS email relay failed (${errors.join('; ')})`,
      'EMAIL_TRANSPORT_ERROR',
    );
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
          'Set EMAIL_WEBHOOK_URL (see backend/scripts/googleAppsScriptEmailRelay.gs) or BREVO_API_KEY on Render.',
        );
        throw createConfigError(
          'Email delivery timed out because cloud SMTP ports are blocked and EMAIL_WEBHOOK_URL / BREVO_API_KEY is not active on this Render service.',
          'SMTP_BLOCKED_ON_RENDER',
        );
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
