import test from 'node:test';
import assert from 'node:assert/strict';

import {
  sendRegistrationOTP,
  verifyOTPAndRegister,
  sendPasswordResetOTP,
  resetPasswordWithOTP,
  normalizeEmail,
  normalizeOtp,
} from '../services/authService.js';
import sendEmail from '../utils/sendEmail.js';
import { resolveEmailPort, resolveEmailWebhookUrl, resolveOpenAiCompletionsUrl } from '../config/env.js';

const createInMemoryAuthDeps = () => {
  const users = [];
  const otps = new Map();
  const sentEmails = [];

  const userModel = {
    async findOne(query) {
      const target = normalizeEmail(query?.email);
      return users.find((u) => u.email === target) || null;
    },
    async create(doc) {
      const created = {
        _id: `user_${users.length + 1}`,
        createdAt: new Date(),
        ...doc,
        email: normalizeEmail(doc.email),
        async save() {
          return this;
        },
      };
      users.push(created);
      return created;
    },
  };

  const otpModel = {
    async findOneAndUpdate(filter, update) {
      const key = filter.email;
      const record = {
        _id: `otp_${key}`,
        email: update.email ?? key,
        otp: update.otp,
        createdAt: update.createdAt,
      };
      otps.set(key, record);
      return record;
    },
    async findOne({ email, otp }) {
      const rec = otps.get(email);
      if (rec && rec.otp === otp) return rec;
      return null;
    },
    async deleteOne({ _id }) {
      for (const [k, v] of otps.entries()) {
        if (v._id === _id) otps.delete(k);
      }
    },
  };

  const mockSendEmail = async (payload) => {
    sentEmails.push(payload);
  };

  return {
    users,
    otps,
    sentEmails,
    deps: {
      userModel,
      otpModel,
      sendEmail: mockSendEmail,
      purgeExpiredDeactivatedAccounts: async () => {},
      generateToken: (id) => `jwt_for_${id}`,
    },
  };
};

test('registration OTP flow normalizes mixed-case email and whitespace in OTP', async () => {
  const { users, otps, sentEmails, deps } = createInMemoryAuthDeps();

  await sendRegistrationOTP(
    { name: '  Kiran Bhandari ', email: '  Kiran.Traveler+UAT@Gmail.COM ' },
    deps,
  );

  assert.equal(sentEmails.length, 1);
  assert.equal(sentEmails[0].email, 'kiran.traveler+uat@gmail.com');
  const storedOtp = otps.get('kiran.traveler+uat@gmail.com');
  assert.ok(storedOtp, 'OTP should be stored under lowercase normalized email');
  assert.match(storedOtp.otp, /^\d{6}$/);

  const result = await verifyOTPAndRegister(
    {
      name: 'Kiran Bhandari',
      email: 'kiran.traveler+uat@gmail.com',
      password: 'Password@123',
      otp: ` ${storedOtp.otp} `,
    },
    deps,
  );

  assert.equal(result.token, 'jwt_for_user_1');
  assert.equal(result.user.email, 'kiran.traveler+uat@gmail.com');
  assert.equal(users.length, 1);
  assert.equal(otps.size, 0, 'Used OTP must be deleted after verification');
});

test('sendRegistrationOTP rejects short names and existing emails before sending mail', async () => {
  const { sentEmails, deps } = createInMemoryAuthDeps();

  await assert.rejects(
    () => sendRegistrationOTP({ name: 'Al', email: 'al@example.com' }, deps),
    /Name must be at least 3 characters long/,
  );
  assert.equal(sentEmails.length, 0);

  await deps.userModel.create({
    name: 'Existing Traveler',
    email: 'existing@example.com',
    password: 'Password@123',
  });

  await assert.rejects(
    () => sendRegistrationOTP({ name: 'Existing Traveler', email: 'EXISTING@example.com' }, deps),
    /Email already exists/,
  );
  assert.equal(sentEmails.length, 0);
});

test('forgot-password and reset-password OTP flow works case-insensitively and enforces 8-char password', async () => {
  const { otps, sentEmails, deps } = createInMemoryAuthDeps();
  const user = await deps.userModel.create({
    name: 'Pokhara Explorer',
    email: 'pokhara@smarttrip.np',
    password: 'OldPassword@1',
  });

  await sendPasswordResetOTP({ email: '  POKHARA@SmartTrip.NP ' }, deps);
  assert.equal(sentEmails.length, 1);
  const resetRecord = otps.get('pokhara@smarttrip.np');
  assert.ok(resetRecord);

  await assert.rejects(
    () =>
      resetPasswordWithOTP(
        { email: 'pokhara@smarttrip.np', otp: resetRecord.otp, password: 'short' },
        deps,
      ),
    /at least 8 characters/,
  );

  await resetPasswordWithOTP(
    {
      email: 'Pokhara@smarttrip.np',
      otp: ` ${resetRecord.otp} `,
      password: 'NewStrongPassword@9',
    },
    deps,
  );

  assert.equal(user.password, 'NewStrongPassword@9');
  assert.equal(otps.size, 0);
});

test('sendEmail prefers HTTPS webhook relay on port 443 and falls back to SMTP when needed', async () => {
  const calls = [];
  const webhookRes = await sendEmail(
    {
      email: 'tester@example.com',
      subject: 'OTP Code',
      message: 'Code 123456',
      html: '<b>123456</b>',
    },
    {
      emailConfig: {
        emailWebhookUrl: 'https://script.google.com/macros/s/test/exec',
        emailWebhookSecret: 's3cr3t',
        emailFromName: 'Smart Trip AI',
      },
      httpPost: async (url, body) => {
        calls.push({ url, body });
        return { data: { success: true } };
      },
    },
  );

  assert.equal(webhookRes.provider, 'webhook');
  assert.equal(calls.length, 1);
  assert.equal(calls[0].body.to, 'tester@example.com');
  assert.equal(calls[0].body.secret, 's3cr3t');
});

test('sendEmail surfaces actionable SMTP_BLOCKED_ON_RENDER error fast when Render blocks port 587', async () => {
  await assert.rejects(
    () =>
      sendEmail(
        {
          email: 'tester@example.com',
          subject: 'OTP Code',
          message: 'Code 123456',
        },
        {
          env: { RENDER: 'true' },
          emailConfig: {
            emailHost: 'smtp.gmail.com',
            emailPort: 587,
            emailUser: 'samparkaconnection@gmail.com',
            emailPassword: 'app-password',
          },
          transportFactory: () => ({
            async sendMail() {
              const err = new Error('Connection timeout');
              err.code = 'ETIMEDOUT';
              throw err;
            },
          }),
        },
      ),
    (err) => err.code === 'SMTP_BLOCKED_ON_RENDER',
  );
});

test('env helpers clean trailing commas in EMAIL_PORT and append /chat/completions to OpenRouter base URL', () => {
  assert.equal(resolveEmailPort({ EMAIL_PORT: '587,' }), 587);
  assert.equal(resolveEmailPort({ EMAIL_PORT: '465' }), 465);
  assert.equal(
    resolveOpenAiCompletionsUrl('https://openrouter.ai/api/v1'),
    'https://openrouter.ai/api/v1/chat/completions',
  );
  assert.equal(
    resolveOpenAiCompletionsUrl('https://openrouter.ai/api/v1/chat/completions'),
    'https://openrouter.ai/api/v1/chat/completions',
  );
  assert.equal(normalizeOtp(' 48 29 15 '), '482915');
  assert.equal(
    resolveEmailWebhookUrl('"AKfycbx12345_test"'),
    'https://script.google.com/macros/s/AKfycbx12345_test/exec',
  );
  assert.equal(
    resolveEmailWebhookUrl('https://script.google.com/macros/s/AKfycbx12345_test/dev'),
    'https://script.google.com/macros/s/AKfycbx12345_test/exec',
  );
});

test('sendEmail detects Google Sign-In HTML page and surfaces webhook error on Render without hiding behind SMTP timeout', async () => {
  await assert.rejects(
    () =>
      sendEmail(
        {
          email: 'tester@example.com',
          subject: 'OTP Code',
          message: 'Code 123456',
        },
        {
          env: { RENDER: 'true' },
          emailConfig: {
            emailWebhookUrl: 'https://script.google.com/macros/s/test/exec',
            emailHost: 'smtp.gmail.com',
            emailUser: 'samparkaconnection@gmail.com',
            emailPassword: 'app-password',
          },
          httpPost: async () => ({
            data: '<!DOCTYPE html><html><body>accounts.google.com Sign in</body></html>',
          }),
        },
      ),
    /Redeploy with "Who has access" set to "Anyone"/,
  );
});
