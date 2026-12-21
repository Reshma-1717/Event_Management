// VVITU EventHub - Google Apps Script HTTPS Email Webhook (Zero API Keys Needed)
// Setup steps:
// 1. Open https://script.google.com with your Gmail account and click "New project".
// 2. Replace the editor code with this script and click Save.
// 3. Click Deploy -> New deployment -> Select type: "Web app".
// 4. Set "Execute as" = Me, and "Who has access" = Anyone -> Click Deploy & Authorize Gmail.
// 5. Copy the Web App URL (https://script.google.com/macros/s/.../exec) and set:
//    GOOGLE_SCRIPT_WEBHOOK_URL=<your-web-app-url> in local .env and Render Environment Variables.

// Handle HTTPS POST requests from VVITU EventHub backend to send OTP, reset-link, and confirmation emails.
function doPost(e) {
  try {
    var raw = (e && e.postData && e.postData.contents) || "{}";
    var data = JSON.parse(raw);
    var to = String(data.to || "").trim();
    var subject = String(data.subject || "VVITU EventHub Notification").trim();
    var body = String(data.body || "");
    var html = String(data.html || "");

    if (!to) {
      return _jsonOut({ ok: false, error: "Recipient email address is required." });
    }

    var options = { name: String(data.sender_name || "VVITU EventHub") };
    if (html) {
      options.htmlBody = html;
    }

    MailApp.sendEmail(to, subject, body, options);
    return _jsonOut({ ok: true, to: to });
  } catch (err) {
    return _jsonOut({ ok: false, error: String(err) });
  }
}

// Handle GET requests so opening the Web App URL in a browser verifies deployment status.
function doGet() {
  return _jsonOut({ ok: true, service: "VVITU EventHub Google Apps Script Email Webhook" });
}

// Serialize a JavaScript object as an Apps Script JSON HTTP response.
function _jsonOut(payload) {
  return ContentService.createTextOutput(JSON.stringify(payload)).setMimeType(
    ContentService.MimeType.JSON
  );
}
