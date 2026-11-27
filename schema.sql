-- Cloudflare D1 schema for TN Command Centre (AI-S05)
CREATE TABLE IF NOT EXISTS messages (
  id TEXT PRIMARY KEY,
  channel TEXT, sender TEXT, body TEXT,
  district TEXT, need TEXT, urgency INTEGER, prio TEXT,
  is_duplicate INTEGER DEFAULT 0, merged_into TEXT,
  status TEXT DEFAULT 'Pending', created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
-- Per-user multi-channel prefs: sms/call/whatsapp can be toggled per contact
CREATE TABLE IF NOT EXISTS contacts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT, phone TEXT UNIQUE, district TEXT, grp TEXT,
  ch_sms INTEGER DEFAULT 1,
  ch_call INTEGER DEFAULT 0,
  ch_wa INTEGER DEFAULT 0,
  wa_number TEXT DEFAULT '',
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS campaigns (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  kind TEXT, sender_id TEXT, body TEXT, audience TEXT,
  status TEXT DEFAULT 'queued', provider_resp TEXT,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
