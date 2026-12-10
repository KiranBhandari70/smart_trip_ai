/**
 * Google Apps Script HTTPS Email Relay for Smart Trip AI (Render Free Tier compatible)
 *
 * IMPORTANT — DO NOT SKIP STEP 3 (AUTHORIZE MAILAPP):
 * 1. Open https://script.google.com/home while signed into samparkaconnection@gmail.com
 * 2. Paste this entire file into Code.gs and press Ctrl+S to save.
 * 3. In the top toolbar dropdown (next to "Run"), select `authorizeMailPermission` and click **Run**:
 *      - Click "Review permissions" -> choose samparkaconnection@gmail.com
 *      - Click "Advanced" -> "Go to Untitled project (unsafe)" -> "Allow"
 *      - Confirm Execution log says: "MailApp authorized! Remaining daily quota: ..."
 * 4. Click "Deploy" -> "New deployment" -> Gear icon -> "Web app":
 *      - Execute as: "Me"
 *      - Who has access: "Anyone"   <-- MUST be "Anyone" (NOT "Anyone with Google Account"!)
 * 5. Click "Deploy", copy the **Web app URL** (`https://script.google.com/macros/s/AKfycb.../exec`),
 *    and add it in Render Dashboard -> `smart-trip-ai-t07z` (Node backend) -> Environment:
 *      Key:   EMAIL_WEBHOOK_URL
 *      Value: https://script.google.com/macros/s/AKfycb.../exec
 */

const SHARED_SECRET = ''; // Optional: leave empty unless EMAIL_WEBHOOK_SECRET is also set on Render

// Run this function ONCE in the Apps Script editor toolbar to grant MailApp permission!
function authorizeMailPermission() {
  const quota = MailApp.getRemainingDailyQuota();
  Logger.log('MailApp authorized! Remaining daily quota: ' + quota);
}

function doGet() {
  return jsonResponse({
    success: true,
    service: 'Smart Trip AI Email Relay',
    status: 'ready',
  });
}

function doPost(e) {
  try {
    const rawBody = (e && e.postData && e.postData.contents) || '{}';
    const payload = JSON.parse(rawBody);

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
