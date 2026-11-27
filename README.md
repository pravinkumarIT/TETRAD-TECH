# TNSDMA Disaster Response Dashboard

The Node.js server serves the dashboard and provides Fast2SMS and OmniDimension APIs.

## Run locally

1. Install Node.js 20 or newer.
2. Copy `.dev.vars.example` to `.dev.vars`.
3. Set `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `FLASH2SMS_API_KEY`, and `OMNIDIMENSION_API_KEY` in `.dev.vars`.
4. Run `npm ci`, then `npm start`.
5. Open `http://localhost:8787`.

Run the API unit tests with `npm test`. Tests use mocked provider responses and do not send SMS or calls.

## Deploy on Render

1. Push this repository to GitHub and create a Render Blueprint from it, or create a Node Web Service using `npm ci` and `npm start`.
2. Set `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `FLASH2SMS_API_KEY`, and `OMNIDIMENSION_API_KEY` in Render's environment settings.
3. Deploy. Render checks `GET /api/health`.

The keys are server-side only; never put them in browser code or commit `.dev.vars`. Render's local filesystem is ephemeral, so user/account data may not persist across restarts.

WhatsApp and Gmail browser automation requires a local Chrome session and is not available on Render. It is disabled in the Render Blueprint; the SMS and voice-call APIs work independently.
