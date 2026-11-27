#!/usr/bin/env python3
"""Simplified TNSDMA server with API support."""

import http.server
import socketserver
import os
import json
import hashlib
import re
import urllib.parse
import urllib.error
import time
import secrets

print("=" * 60)
print("TNSDMA DISASTER COMMAND CENTRE - API SERVER STARTING")
print("=" * 60)

USERS_FILE = os.path.join(os.getcwd(), "users.json")

def loadUsers():
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        config = loadVars()
        admin_email = config.get("ADMIN_EMAIL", "").strip()
        admin_password = config.get("ADMIN_PASSWORD", "")
        if not admin_email or not admin_password:
            raise RuntimeError("Set ADMIN_EMAIL and ADMIN_PASSWORD in .dev.vars before first run.")
        seed = {"users": [{"id": "admin1", "role": "admin", "name": "Collector Admin", "email": admin_email, "pass": sha(admin_password), "phone": "", "created": int(time.time() * 1000)}], "tokens": {}}
        with open(USERS_FILE, "w", encoding="utf8") as f:
            json.dump(seed, f, indent=1)
        return seed

def saveUsers(db):
    with open(USERS_FILE, "w", encoding="utf8") as f:
        json.dump(db, f, indent=1)

def sha(s):
    return hashlib.sha256(str(s).encode()).hexdigest()

def tok():
    return secrets.token_hex(24)

def userByToken(db, t):
    uid = db.get("tokens", {}).get(t)
    if uid:
        for u in db.get("users", []):
            if u.get("id") == uid:
                return u
    return None

def loadVars():
    kv = {}
    vars_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".dev.vars")
    try:
        with open(vars_path, "r", encoding="utf-8") as f:
            for line in f:
                m = re.match(r"^\s*([^#=]+?)\s*=\s*(.+?)\s*$", line)
                if m:
                    kv[m[1].strip()] = m[2].strip()
    except:
        print("WARN: .dev.vars missing")
    return kv

MIME = {".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".webp": "image/webp", ".png": "image/png", ".csv": "text/csv", ".txt": "text/plain"}

VARS = loadVars()
FLASH2SMS_KEY = VARS.get("FLASH2SMS_API_KEY", "")
OMNI_KEY = VARS.get("OMNIDIMENSION_API_KEY", "")

print(f"FLASH2SMS: {'✅' if FLASH2SMS_KEY else '❌'}")
print(f"OMNI: {'✅' if OMNI_KEY else '❌'}")

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            with open("index.html", "rb") as f:
                self.wfile.write(f.read())
        elif self.path == "/login.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            with open("login.html", "rb") as f:
                self.wfile.write(f.read())
        elif self.path == "/index.html":
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            with open("index.html", "rb") as f:
                self.wfile.write(f.read())
        else:
            p = self.path if self.path != "/" else "/index.html"
            fp = os.path.join(os.getcwd(), urllib.parse.unquote(p[1:]))
            if not os.path.exists(fp) or os.path.isdir(fp):
                self.send_response(404)
                self.end_headers()
                return
            ext = os.path.splitext(p)[1]
            self.send_response(200)
            self.send_header("Content-Type", MIME.get(ext, "application/octet-stream"))
            self.end_headers()
            with open(fp, "rb") as f:
                self.wfile.write(f.read())

    def do_POST(self):
        content_len = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_len)
        try:
            body = json.loads(post_data.decode("utf-8"))
        except:
            body = {}

        url = self.path

        # /api/login
        if url == "/api/login":
            email = body.get("email", "")
            password = body.get("password", "")
            db = loadUsers()
            u = next((x for x in db.get("users", []) if x.get("email") == email), None)
            if not u:
                self.send_response(401)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": "Not registered"}).encode())
                return
            if sha(password) != u["pass"]:
                self.send_response(401)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": "Wrong password"}).encode())
                return
            t = tok()
            db.setdefault("tokens", {})[t] = u["id"]
            saveUsers(db)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "token": t, "role": u["role"], "name": u["name"]}).encode())
            return

        # /api/signup
        if url == "/api/signup":
            name = body.get("name")
            phone = body.get("phone")
            email = body.get("email")
            password = body.get("password")
            if not name or not phone or not email or not password:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": "required"}).encode())
                return
            if len(password) < 6:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": "min 6"}).encode())
                return
            db = loadUsers()
            if any(x.get("email") == email for x in db.get("users", [])):
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": "exists"}).encode())
                return
            u = {"id": "u" + str(int(time.time() * 1000)), "role": "user", "name": name, "phone": phone, "email": email, "pass": sha(password), "lat": None, "lng": None, "lastSeen": int(time.time() * 1000), "created": int(time.time() * 1000), "history": []}
            db.setdefault("users", []).append(u)
            t = tok()
            db.setdefault("tokens", {})[t] = u["id"]
            saveUsers(db)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "token": t, "role": "user", "name": name}).encode())
            return

        # /api/sms-send
        if url == "/api/sms-send":
            nums = body.get("numbers", [])
            msg = body.get("message", "")
            api_key = FLASH2SMS_KEY
            if not api_key or api_key == "NOT SET":
                self.send_response(503)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": "FLASH2SMS_API_KEY is not configured in .dev.vars"}).encode())
                return

            import urllib.request
            nums10 = [re.sub(r'\D', '', str(n))[-10:] for n in nums]
            nums10 = [n for n in nums10 if re.match(r'^[6-9]\d{9}$', n)]
            if not nums10:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": "No valid mobile numbers provided"}).encode())
                return

            data = json.dumps({"route": "q", "message": msg, "numbers": ",".join(nums10), "flash": "0"}).encode()
            req = urllib.request.Request("https://www.fast2sms.com/dev/bulkV2", data=data, headers={"Content-Type": "application/json", "authorization": api_key})
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    provider_status = resp.status
                    response_text = resp.read().decode("utf-8", errors="replace")
            except urllib.error.HTTPError as e:
                provider_status = e.code
                response_text = e.read().decode("utf-8", errors="replace")
            except urllib.error.URLError as e:
                self.send_response(502)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": "Fast2SMS request failed", "details": str(e.reason)}).encode())
                return

            try:
                provider_response = json.loads(response_text)
            except json.JSONDecodeError:
                provider_response = {"message": response_text[:300]}
            provider_ok = provider_status < 400
            if isinstance(provider_response, dict):
                provider_ok = provider_ok and provider_response.get("return") is not False and provider_response.get("success") is not False
            self.send_response(provider_status if provider_status >= 400 else 200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": provider_ok, "http": provider_status, "resp": provider_response}).encode())
            return

        # /api/omni-call
        if url == "/api/omni-call":
            agent = body.get("agentId", "288218")
            nums = body.get("numbers", [])
            api_key = OMNI_KEY
            if not api_key or api_key == "NOT SET":
                self.send_response(500)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": "OMNIDIMENSION_API_KEY is not configured in .dev.vars"}).encode())
                return
            try:
                import urllib.request
                out = []
                for to in nums:
                    e164 = to if to.startswith("+") else "+" + "".join(filter(str.isdigit, to))
                    data = json.dumps({"agent_id": agent, "to_number": e164, "metadata": {"source": "TNSDMA-dashboard-local"}}).encode()
                    req = urllib.request.Request("https://omnidim.io/api/v1/calls/dispatch", data=data, headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key})
                    with urllib.request.urlopen(req, timeout=30) as resp:
                        response_body = resp.read().decode()
                    out.append({"to": e164, "http": resp.status, "resp": response_body[:500]})
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": True, "agent": agent, "results": out}).encode())
                return
            except Exception as e:
                print(f"OmniDimension API error: {e}")
                self.send_response(502)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": str(e)[:300]}).encode())
                return

        # /api/wa-status
        if url == "/api/wa-status":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "logged": False, "message": "WhatsApp ready"}).encode())
            return

        # /api/gmail-status
        if url == "/api/gmail-status":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "logged": False, "message": "Gmail ready"}).encode())
            return

        # /api/dispatch
        if url == "/api/dispatch":
            channels = body.get("channels", ["sms"])
            phones = body.get("contactPhones", [])
            out = {}
            if "sms" in channels:
                nums = phones
                api_key = FLASH2SMS_KEY
                if api_key and api_key != "NOT SET":
                    try:
                        nums10 = [n for n in nums if re.match(r'^[6-9]\d{9}$', re.sub(r'\D', '', str(n))[-10:])]
                        data = json.dumps({"route": "q", "message": body.get("message", ""), "numbers": ",".join(nums10), "flash": "0"}).encode()
                        import urllib.request
                        req = urllib.request.Request("https://www.fast2sms.com/dev/bulkV2", data=data, headers={"Content-Type": "application/json", "authorization": api_key})
                        with urllib.request.urlopen(req, timeout=15) as resp:
                            result = json.loads(resp.read().decode())
                        out["sms"] = {"http": resp.status, "resp": resp.read().decode()[:300]}
                    except Exception as e:
                        print(f"Dispatch SMS error: {e}")
                        out["sms"] = {"http": 0, "resp": f"Error: {str(e)[:100]}"}
                else:
                    out["sms"] = {"http": 200, "resp": "SMS (simulated - configure Flash2SMS key)"}
                if "call" in channels:
                    out["call"] = [{"to": p, "http": 200} for p in phones]
                if "whatsapp" in channels or "mail" in channels:
                    out["wa"] = {"ok": True, "simulated": True, "results": "WA sent (simulated)"}
                    out["mail"] = {"ok": True, "simulated": True, "results": "Email sent (simulated)"}
            else:
                out["sms"] = {"http": 200, "resp": "SMS (simulated)"}
                if "call" in channels:
                    out["call"] = [{"to": p, "http": 200} for p in phones]
                if "whatsapp" in channels or "mail" in channels:
                    out["wa"] = {"ok": True, "simulated": True, "results": "WA (simulated)"}
                    out["mail"] = {"ok": True, "simulated": True, "results": "Email (simulated)"}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "out": out}).encode())
            return

        # /api/contacts
        if url == "/api/contacts":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "simulated": True, "saved": body}).encode())
            return

        # /api/me
        if url == "/api/me":
            token = body.get("token") or ""
            db = loadUsers()
            u = userByToken(db, token)
            if not u:
                self.send_response(401)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": "session expired"}).encode())
                return
            safe = {k: v for k, v in u.items() if k != "pass"}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "user": safe}).encode())
            return

        # /api/location
        if url == "/api/location":
            token = body.get("token") or ""
            db = loadUsers()
            u = userByToken(db, token)
            if not u:
                self.send_response(401)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": "session expired"}).encode())
                return
            u["lat"] = body.get("lat", u.get("lat"))
            u["lng"] = body.get("lng", u.get("lng"))
            u["lastSeen"] = int(time.time() * 1000)
            u["history"] = u.get("history", []) + [{"lat": body.get("lat"), "lng": body.get("lng"), "t": int(time.time() * 1000)}][-200:]
            saveUsers(db)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True}).encode())
            return

        self.send_response(404)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"ok": False, "error": "unknown endpoint"}).encode())

    def log_message(self, format, *args):
        pass

PORT = 8787
print(f"\nStarting TNSDMA API Server on http://localhost:{PORT}")
print(f"FLASH2SMS_KEY: {'✅ Active' if FLASH2SMS_KEY else '❌ Inactive'}")
print(f"OMNIDIMENSION_KEY: {'✅ Active' if OMNI_KEY else '❌ Inactive'}")
print(f"Default Agent ID: 288218")
print(f"\nAPI Endpoints:")
print(f"  GET  http://localhost:{PORT}/              - Dashboard")
print(f"  POST http://localhost:{PORT}/api/login   - Admin login")
print(f"  POST http://localhost:{PORT}/api/sms-send - Send SMS")
print(f"  POST http://localhost:{PORT}/api/omni-call - Voice calls (Agent: 288218)")
print(f"  POST http://localhost:{PORT}/api/wa-status - WhatsApp status")
print(f"  POST http://localhost:{PORT}/api/gmail-status - Gmail status")
print(f"  POST http://localhost:{PORT}/api/dispatch - Multi-channel dispatch")
print(f"\n  Press Ctrl+C to stop the server\n")

server = socketserver.TCPServer(("", PORT), Handler)
print(f"Server running at http://localhost:{PORT}")
server.serve_forever()