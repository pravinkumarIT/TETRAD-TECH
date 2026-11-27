// Local dev server: serves dashboard + real /api/* (keys from .dev.vars, never browser)
// Run: node server.js   then open http://localhost:8787  (NOT file://)
const http = require("http");
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const PORT = 8787;
const ROOT = __dirname;

// ---- Auth + live-location store (users.json). First-run credentials come from .dev.vars.
const USERS_FILE = path.join(ROOT, "users.json");
function loadUsers() {
  try { return JSON.parse(fs.readFileSync(USERS_FILE, "utf8")); }
  catch (e) {
    if (e.code !== "ENOENT") throw e;
    const config = loadVars();
    const adminEmail = (config.ADMIN_EMAIL || "").trim();
    const adminPassword = config.ADMIN_PASSWORD || "";
    if (!adminEmail || !adminPassword) throw new Error("Set ADMIN_EMAIL and ADMIN_PASSWORD in .dev.vars before first run.");
    const seed = { users: [{ id: "admin1", role: "admin", name: "Collector Admin", email: adminEmail, pass: sha(adminPassword), phone: "", created: Date.now() }], tokens: {} };
    fs.writeFileSync(USERS_FILE, JSON.stringify(seed, null, 1));
    return seed;
  }
}
function saveUsers(db) { fs.writeFileSync(USERS_FILE, JSON.stringify(db, null, 1)); }
const sha = (s) => crypto.createHash("sha256").update(String(s)).digest("hex");
const tok = () => crypto.randomBytes(24).toString("hex");
function userByToken(db, t) { const id = db.tokens[t]; return db.users.find((u) => u.id === id); }

function loadVars() {
  const kv = {};
  try {
    fs.readFileSync(path.join(ROOT, ".dev.vars"), "utf8").split(/\r?\n/).forEach((l) => {
      const m = l.match(/^\s*([^#=]+?)\s*=\s*(.+?)\s*$/);
      if (m) kv[m[1].trim()] = m[2].trim();
    });
  } catch (e) { console.log("WARN: .dev.vars missing — API calls will fail. Copy .dev.vars.example first."); }
  return kv;
}

const MIME = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".webp": "image/webp", ".png": "image/png", ".csv": "text/csv", ".txt": "text/plain" };

function send(res, code, body, type) {
  res.writeHead(code, { "Content-Type": type || "application/json" });
  res.end(body);
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url, "http://x");
  const VARS = loadVars();

  if ((req.method === "POST" && url.pathname.startsWith("/api/")) || (req.method === "GET" && url.pathname === "/api/users")) {
    let raw = "";
    req.on("data", (c) => (raw += c));
    req.on("end", async () => {
      try {
        const body = raw ? JSON.parse(raw) : {};
        if (url.pathname === "/api/omni-call") {
          const agent = parseInt(body.agentId || "288218", 10);
          const nums = body.numbers || [];
          const out = [];
          for (const to of nums) {
            const e164 = to.startsWith("+") ? to : "+" + String(to).replace(/\D/g, "");
            const r = await fetch("https://omnidim.io/api/v1/calls/dispatch", {
              method: "POST",
              headers: { "Content-Type": "application/json", Authorization: "Bearer " + VARS.OMNIDIMENSION_API_KEY },
              body: JSON.stringify({ agent_id: agent, to_number: e164, metadata: { source: "TNSDMA-dashboard-local", note: (body.message || "").slice(0, 200) } })
            });
            out.push({ to: e164, http: r.status, resp: (await r.text()).slice(0, 500) });
          }
          return send(res, 200, JSON.stringify({ ok: true, agent, results: out }));
        }
        if (url.pathname === "/api/sms-send") {
          const to10 = (body.numbers || []).map((n) => String(n).replace(/\D/g, "").slice(-10)).filter((n) => /^[6-9]\d{9}$/.test(n));
          const r = await fetch("https://www.fast2sms.com/dev/bulkV2", {
            method: "POST",
            headers: { "Content-Type": "application/json", authorization: VARS.FLASH2SMS_API_KEY },
            body: JSON.stringify({ route: "q", message: body.message, numbers: to10.join(","), flash: "0" })
          });
          const txt = await r.text();
          return send(res, 200, JSON.stringify({ ok: r.ok, http: r.status, resp: txt.slice(0, 1000) }));
        }
        if (url.pathname === "/api/dispatch") {
          const channels = body.channels || ["sms"];
          const phones = body.contactPhones || [];
          const out = {};
          if (channels.includes("sms")) {
            const to10 = phones.map((n) => String(n).replace(/\D/g, "").slice(-10)).filter((n) => /^[6-9]\d{9}$/.test(n));
            const r = await fetch("https://www.fast2sms.com/dev/bulkV2", {
              method: "POST",
              headers: { "Content-Type": "application/json", authorization: VARS.FLASH2SMS_API_KEY },
              body: JSON.stringify({ route: "q", message: body.message, numbers: to10.join(","), flash: "0" })
            });
            out.sms = { http: r.status, resp: (await r.text()).slice(0, 500) };
          }
          if (channels.includes("call")) {
            out.call = [];
            for (const to of phones) {
              const e164 = to.startsWith("+") ? to : "+" + String(to).replace(/\D/g, "");
              const r = await fetch("https://omnidim.io/api/v1/calls/dispatch", {
                method: "POST",
                headers: { "Content-Type": "application/json", Authorization: "Bearer " + VARS.OMNIDIMENSION_API_KEY },
                body: JSON.stringify({ agent_id: 288218, to_number: e164, metadata: { source: "TNSDMA-dashboard-local" } })
              });
              out.call.push({ to: e164, http: r.status });
            }
          }
          if (channels.includes("whatsapp") || channels.includes("mail")) {
            const auto = require("./auto.js");
            if (channels.includes("whatsapp")) out.wa = await auto.waSend(phones, body.message || "");
            if (channels.includes("mail")) out.mail = await auto.gmailSend(body.emails || [], body.subject || "TNSDMA Alert", body.message || "");
          }
          return send(res, 200, JSON.stringify({ ok: true, out }));
        }
        // --- Web-automation sends (WhatsApp and Gmail). SMS & Call blocks above untouched.
        if (url.pathname === "/api/wa-status") {
          const auto = require("./auto.js");
          return send(res, 200, JSON.stringify(await auto.waStatus()));
        }
        if (url.pathname === "/api/wa-send") {
          const auto = require("./auto.js");
          return send(res, 200, JSON.stringify(await auto.waSend(body.numbers || [], body.message || "")));
        }
        if (url.pathname === "/api/gmail-status") {
          const auto = require("./auto.js");
          return send(res, 200, JSON.stringify(await auto.gmailStatus()));
        }
        if (url.pathname === "/api/gmail-send") {
          const auto = require("./auto.js");
          return send(res, 200, JSON.stringify(await auto.gmailSend(body.emails || [], body.subject || "", body.message || "")));
        }
        if (url.pathname === "/api/auto-reply-status") {
          const auto = require("./auto.js");
          return send(res, 200, JSON.stringify(auto.autoReplyStatus()));
        }
        if (url.pathname === "/api/contacts") {
          return send(res, 200, JSON.stringify({ ok: true, simulated: true, saved: body }));
        }
        // ---- Auth + live locations (login page, user/admin split)
        if (url.pathname === "/api/signup") {
          const db = loadUsers();
          const { name, phone, email, password, lat, lng } = body;
          if (!name || !phone || !email || !password) return send(res, 400, JSON.stringify({ ok: false, error: "name, phone, email, password required" }));
          if (String(password).length < 6) return send(res, 400, JSON.stringify({ ok: false, error: "Password min 6 characters" }));
          if (db.users.some((u) => u.email === email)) return send(res, 400, JSON.stringify({ ok: false, error: "Email already registered — please login" }));
          const u = { id: "u" + Date.now(), role: "user", name, phone, email, pass: sha(password), lat: lat || null, lng: lng || null, lastSeen: Date.now(), created: Date.now(), history: (lat ? [{ lat, lng, t: Date.now() }] : []) };
          db.users.push(u);
          const t = tok(); db.tokens[t] = u.id; saveUsers(db);
          return send(res, 200, JSON.stringify({ ok: true, token: t, role: "user", name }));
        }
        if (url.pathname === "/api/login") {
          const db = loadUsers();
          const { email, password, phone } = body;
          const u = db.users.find((x) => x.email === email);
          if (!u) return send(res, 401, JSON.stringify({ ok: false, error: "Not registered — please sign up" }));
          if (sha(password || "") !== u.pass) return send(res, 401, JSON.stringify({ ok: false, error: "Wrong password" }));
          const t = tok(); db.tokens[t] = u.id; saveUsers(db);
          return send(res, 200, JSON.stringify({ ok: true, token: t, role: u.role, name: u.name }));
        }
        if (url.pathname === "/api/me") {
          const db = loadUsers();
          const u = userByToken(db, body.token || "");
          if (!u) return send(res, 401, JSON.stringify({ ok: false, error: "session expired" }));
          const { pass, ...safe } = u;
          return send(res, 200, JSON.stringify({ ok: true, user: safe }));
        }
        if (url.pathname === "/api/location") {
          const db = loadUsers();
          const u = userByToken(db, body.token || "");
          if (!u) return send(res, 401, JSON.stringify({ ok: false, error: "session expired" }));
          u.lat = body.lat; u.lng = body.lng; u.lastSeen = Date.now();
          u.history = (u.history || []).concat([{ lat: body.lat, lng: body.lng, t: Date.now() }]).slice(-200);
          saveUsers(db);
          return send(res, 200, JSON.stringify({ ok: true }));
        }
        if (url.pathname === "/api/users") {
          const db = loadUsers();
          const me = userByToken(db, url.searchParams.get("token") || "");
          if (!me || me.role !== "admin") return send(res, 403, JSON.stringify({ ok: false, error: "admin only" }));
          const list = db.users.filter((u) => u.role === "user").map((u) => ({ id: u.id, name: u.name, phone: u.phone, email: u.email, lat: u.lat, lng: u.lng, lastSeen: u.lastSeen, created: u.created }));
          return send(res, 200, JSON.stringify({ ok: true, users: list }));
        }
        return send(res, 404, JSON.stringify({ ok: false, error: "unknown endpoint" }));
      } catch (e) { return send(res, 500, JSON.stringify({ ok: false, error: String(e) })); }
    });
    return;
  }

  // static
  let p = url.pathname === "/" ? "/index.html" : url.pathname;
  const fp = path.join(ROOT, decodeURIComponent(p));
  if (!fp.startsWith(ROOT) || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) return send(res, 404, "not found", "text/plain");
  send(res, 200, fs.readFileSync(fp), MIME[path.extname(fp)] || "application/octet-stream");
});

server.listen(PORT, "127.0.0.1", () => {
  const auto = require("./auto.js");
  console.log("TNSDMA Command Centre live at http://localhost:" + PORT + "\nOpen THAT url (not file://) so Trigger/ Send hit the real APIs.");
  console.log("Auto-reply configuration:", auto.startAutoReply(loadVars()));
});
