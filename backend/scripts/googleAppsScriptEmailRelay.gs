/**
 * Google Apps Script HTTPS Email Relay for Smart Trip AI (Render Free Tier compatible)
 *
 * Why this exists:
 * Render Free Web Services block outbound TCP traffic on SMTP ports 25, 465, and 587,
 * while outbound HTTPS (port 443) is open. Deploying this script on your Gmail account
 * (e.g. samparkaconnection@gmail.com) lets the Render backend send OTP emails over HTTPS
 * from your real Gmail inbox to any recipient for free.
 *
 * 1-Minute Setup:
 * 1. Open https://script.google.com while signed into samparkaconnection@gmail.com
 * 2. Click "New project", paste this entire file into Code.gs, and save.
 * 3. (Optional) Set SHARED_SECRET below and set the same value in Render's EMAIL_WEBHOOK_SECRET.
 * 4. Click "Deploy" -> "New deployment" -> Select type: "Web app":
 *      - Execute as: "Me"
 *      - Who has access: "Anyone"
 * 5. Authorize when prompted, copy the Web App URL (`https://script.google.com/macros/s/.../exec`),
 *    and add it to your Render backend Environment Variables as:
 *      EMAIL_WEBHOOK_URL=https://script.google.com/macros/s/.../exec
 */

const SHARED_SECRET = ''; // Optional: set a secret string and match EMAIL_WEBHOOK_SECRET in backend env

function doPost(e) {
  try {
    const payload = JSON.parse((e && e.postData && e.postData.contents) || '{}');

    if (SHARED_SECRET && payload.secret !== SHARED_SECRET) {
      return jsonResponse({ success: false, error: 'Unauthorized webhook secret' });
    }

    const to = String(payload.to || '').trim();
    const subject = String(payload.subject || 'Smart Trip AI Notification').trim();
    const text = String(payload.text || '').trim();
    const html = String(payload.html || '').trim();
    const fromName = String(payload.fromName || 'Smart Trip AI').trim();

    if (!to) {
      return jsonResponse({ success: false, error: 'Missing recipient email (to)' });
    }

    MailApp.sendEmail({
      to: to,
      subject: subject,
      body: text || 'Your Smart Trip AI verification code is inside this email.',
      htmlBody: html || undefined,
      name: fromName,
    });

    return jsonResponse({ success: true });
  } catch (err) {
    return jsonResponse({ success: false, error: String(err && err.message ? err.message : err) });
  }
}

function jsonResponse(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}
