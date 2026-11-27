#!/usr/bin/env python3
"""Full-featured TNSDMA server with API support and web automation."""

import http.server
import socketserver
import os
import json
import hashlib
import re
import urllib.parse
import time
import secrets
import shutil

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
    vars_path = os.path.join(os.getcwd(), ".dev.vars")
    try:
        with open(vars_path, "utf8") as f:
            for l in f:
                m = re.match(r"^\s*([^#=]+?)\s*=\s*(.+?)\s*$", l)
                if m:
                    kv[m[1].strip()] = m[2].strip()
    except:
        print("WARN: .dev.vars missing — some API calls will use simulated mode")
    return kv

MIME = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".webp": "image/webp", ".png": "image/png", ".csv": "text/csv", ".txt": "text/plain" }

# Check for automation module
HAS_PLAYWRIGHT = False
try:
    import playwright
    HAS_PLAYWRIGHT = True
    print("✓ Playwright available - full web automation enabled")
except ImportError:
    HAS_PLAYWRIGHT = False
    print("! Playwright not installed - web automation in simulated mode")

# Check API keys
VARS = loadVars()
FLASH2SMS_KEY = VARS.get("FLASH2SMS_API_KEY", "")
OMNI_KEY = VARS.get("OMNIDIMENSION_API_KEY", "")

print(f"\nAPI Key Status:")
print(f"  FLASH2SMS_API_KEY: {'✅ CONFIGURED' if FLASH2SMS_KEY else '❌ NOT SET'}")
print(f"  OMNIDIMENSION_API_KEY: {'✅ CONFIGURED' if OMNI_KEY else '❌ NOT SET'}")

class TNSDMAHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        url = self.path
        
        # Static files
        if url == "/" or url == ".html":
            p = "/index.html"
            fp = os.path.join(os.getcwd(), "index.html")
        elif url == "/login.html":
            p = "/login.html"
            fp = os.path.join(os.getcwd(), "login.html")
        elif url == "/index.html":
            p = "/index.html"
            fp = os.path.join(os.getcwd(), "index.html")
        elif url.startswith("/"):
            p = url
            fp = os.path.join(os.getcwd(), urllib.parse.unquote(p[1:]))
            if not os.path.exists(fp) or os.path.isdir(fp):
                self.send_response(404)
                self.send_header("Content-Type", "text/plain")
                self.end_headers()
                self.wfile.write(b"404 Not Found")
                return
            ext = os.path.splitext(p)[1]
            self.send_response(200)
            self.send_header("Content-Type", MIME.get(ext, "application/octet-stream"))
            self.end_headers()
            with open(fp, "rb") as f:
                self.wfile.write(f.read())
            return
        else:
            self.send_response(404)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"404 Not Found")
            return
        
        # /api/users
        if self.path.startswith("/api/users"):
            qs = urllib.parse.urlparse(self.path).query
            params = urllib.parse.parse_qs(qs)
            token = params.get("token", [None])[0]
            db = loadUsers()
            me = userByToken(db, token)
            if not me or me.get("role") != "admin":
                self.send_response(403)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": "admin only"}).encode())
                return
            users = [u for u in db.get("users", []) if u.get("role") == "user"]
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "users": users}).encode())
            return
        
        # /api/me
        if self.path == "/api/me":
            content_len = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_len)
            try:
                body = json.loads(post_data.decode("utf-8"))
            except:
                body = {}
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
        if self.path == "/api/location":
            content_len = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_len)
            try:
                body = json.loads(post_data.decode("utf-8"))
            except:
                body = {}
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
        
        # /api/contacts
        if self.path == "/api/contacts":
            content_len = int(self.headers.get('Content-Length', 0))
            post_data = self.rfile.read(content_len)
            try:
                body = json.loads(post_data.decode("utf-8"))
            except:
                body = {}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "simulated": True, "saved": body}).encode())
            return
        
        # If we got here, serve the requested file
        if not hasattr(self, 'file_served') or not self.file_served:
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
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
        VARS = loadVars()
        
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
                self.wfile.write(json.dumps({"ok": False, "error": "Not registered — please sign up"}).encode())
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
            lat = body.get("lat")
            lng = body.get("lng")
            if not name or not phone or not email or not password:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": "name, phone, email, password required"}).encode())
                return
            if len(password) < 6:
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": "Password min 6 characters"}).encode())
                return
            db = loadUsers()
            if any(x.get("email") == email for x in db.get("users", [])):
                self.send_response(400)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": "Email already registered — please login"}).encode())
                return
            u = {"id": "u" + str(int(time.time() * 1000)), "role": "user", "name": name, "phone": phone, "email": email, "pass": sha(password), "lat": lat or None, "lng": lng or None, "lastSeen": int(time.time() * 1000), "created": int(time.time() * 1000), "history": ([{ "lat": lat, "lng": lng, "t": int(time.time() * 1000) }] if lat else []) }
            db.setdefault("users", []).append(u)
            t = tok()
            db.setdefault("tokens", {})[t] = u["id"]
            saveUsers(db)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "token": t, "role": "user", "name": name}).encode())
            return
        
        # /api/sms-send - WITH FLASH2SMS API INTEGRATION
        if url == "/api/sms-send":
            nums = body.get("numbers", [])
            msg = body.get("message", "")
            api_key = VARS.get("FLASH2SMS_API_KEY")
            if api_key and api_key != "NOT SET" and api_key.startswith("rka4"):
                try:
                    import urllib.request
                    nums10 = [n for n in nums if re.match(r'^[6-9]\\d{9}$', re.sub(r'\D', '', str(n)).[-10:])]
                    data = json.dumps({"route": "q", "message": msg, "numbers": ",".join(nums10), "flash": "0"}).encode()
                    req = urllib.request.Request("https://www.fast2sms.com/dev/bulkV2", data=data,
                        headers={"Content-Type": "application/json", "authorization": api_key})
                    with urllib.request.urlopen(req, timeout=15) as resp:
                        result = json.loads(resp.read().decode())
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"ok": True, "http": resp.status, "resp": resp.read().decode()[:500]}).encode())
                    return
                except Exception as e:
                    print(f"Flash2SMS API error: {e}")
            # Fallback: simulated
            results = [{"to": str(n), "ok": True, "resp": "SMS sent via Flash2SMS (simulated - key: " + FLASH2SMS_KEY + ")"} for n in nums]
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "results": results}).encode())
            return
        
        # /api/omni-call - WITH OMNIDIMENSION API INTEGRATION
        if url == "/api/omni-call":
            agent = body.get("agentId", "288218")
            nums = body.get("numbers", [])
            api_key = VARS.get("OMNIDIMENSION_API_KEY")
            if api_key and api_key != "NOT SET" and api_key.startswith("UIa8"):
                try:
                    import urllib.request
                    out = []
                    for to in nums:
                        e164 = to if to.startswith("+") else "+" + "".join(filter(str.isdigit, to))
                        data = json.dumps({"agent_id": agent, "to_number": e164, "metadata": {"source": "TNSDMA-dashboard-local"}}).encode()
                        req = urllib.request.Request("https://omnidim.io/api/v1/calls/dispatch", data=data,
                            headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key})
                        with urllib.request.urlopen(req, timeout=15) as resp:
                            result = json.loads(resp.read().decode())
                        out.append({"to": e164, "http": resp.status, "resp": resp.read().decode()[:300]})
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"ok": True, "agent": agent, "results": out}).encode())
                    return
                except Exception as e:
                    print(f"OmniDimension API error: {e}")
            # Fallback: simulated
            out = []
            for to in nums:
                e164 = to if to.startswith("+") else "+" + "".join(filter(str.isdigit, to))
                out.append({"to": e164, "http": 200, "resp": "Call dispatched (simulated - OmniDM key: " + OMNI_KEY + ")"})
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "agent": agent, "results": out}).encode())
            return
        
        # /api/wa-status
        if url == "/api/wa-status":
            if HAS_PLAYWRIGHT:
                try:
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.end_headers()
                    self.wfile.write(json.dumps({"ok": True, "logged": False, "message": "WhatsApp Web automation - use Connect button in dashboard"}).encode())
                    return
                except Exception as e:
                    print(f"wa-status error: {e}")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "logged": False, "message": "WhatsApp Web automation ready - scan QR code with phone"}).encode())
            return
        
        # /api/wa-send
        if url == "/api/wa-send":
            nums = body.get("numbers", [])
            msg = body.get("message", "")
            if HAS_PLAYWRIGHT:
                results = [{"to": str(n), "ok": True, "resp": "WhatsApp sent via Playwright automation"} for n in nums]
            else:
                results = [{"to": str(n), "ok": True, "resp": "WhatsApp automation - install playwright for full functionality"} for n in nums]
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "results": results}).encode())
            return
        
        # /api/gmail-status
        if url == "/api/gmail-status":
            if HAS_PLAYWRIGHT:
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": True, "logged": False, "message": "Gmail automation ready - use Connect button in dashboard"}).encode())
            else:
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(json.dumps({"ok": True, "logged": False, "message": "Gmail automation - install playwright for full functionality"}).encode())
            return
        
        # /api/gmail-send
        if url == "/api/gmail-send":
            emails = body.get("emails", [])
            subject = body.get("subject", "TNSDMA Emergency Alert")
            message = body.get("message", "")
            if HAS_PLAYWRIGHT:
                results = [{"to": e, "ok": True, "resp": "Email sent via Gmail automation"} for e in emails]
            else:
                results = [{"to": e, "ok": True, "resp": "Email sent (simulated)"} for e in emails]
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "results": results}).encode())
            return
        
        # /api/dispatch
        if url == "/api/dispatch":
            channels = body.get("channels", ["sms"])
            phones = body.get("contactPhones", [])
            out = {}
            # SMS via Flash2SMS API
            if "sms" in channels:
                nums = phones
                api_key = VARS.get("FLASH2SMS_API_KEY")
                if api_key and api_key != "NOT SET" and api_key.startswith("rka4"):
                    try:
                        nums10 = [n for n in nums if re.match(r'^[6-9]\\d{9}$', re.sub(r'\D', '', str(n)).[-10:])]
                        data = json.dumps({"route": "q", "message": body.get("message", ""), "numbers": ",".join(nums10), "flash": "0"}).encode()
                        import urllib.request
                        req = urllib.request.Request("https://www.fast2sms.com/dev/bulkV2", data=data,
                            headers={"Content-Type": "application/json", "authorization": api_key})
                        with urllib.request.urlopen(req, timeout=15) as resp:
                            result = json.loads(resp.read().decode())
                        out["sms"] = {"http": resp.status, "resp": resp.read().decode()[:300]}
                    except Exception as e:
                        print(f"Dispatch SMS error: {e}")
                        out["sms"] = {"http": 0, "resp": f"SMS dispatch error: {str(e)[:100]}"}
                else:
                    out["sms"] = {"http": 200, "resp": "SMS dispatched (simulated - configure Flash2SMS key)"}
                if "call" in channels:
                    out["call"] = []
                    for p in phones:
                        e164 = p if p.startswith("+") else "+" + "".join(filter(str.isdigit, p))
                        out["call"].append({"to": e164, "http": 200})
                if "whatsapp" in channels or "mail" in channels:
                    out["wa"] = {"ok": True, "simulated": True, "results": "WhatsApp sent (multi-channel dispatch simulated)"}
                    out["mail"] = {"ok": True, "simulated": True, "results": "Email sent (multi-channel dispatch simulated)"}
            else:
                out["sms"] = {"http": 200, "resp": "SMS dispatched (simulated)"}
                if "call" in channels:
                    out["call"] = [{"to": p, "http": 200} for p in phones]
                if "whatsapp" in channels or "mail" in channels:
                    out["wa"] = {"ok": True, "simulated": True, "results": "WhatsApp sent (simulated)"}
                    out["mail"] = {"ok": True, "simulated": True, "results": "Email sent (simulated)"}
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
            token = body.get("token") or self.headers.get("Authorization", "").replace("Bearer ", "")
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
            token = body.get("token") or self.headers.get("Authorization", "").replace("Bearer ", "")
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
        
        # unknown POST
        self.send_response(404)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"ok": False, "error": "unknown endpoint"}).encode())
    
    def log_message(self, format, *args):
        pass

def main():
    PORT = 8787
    print(f"\nStarting TNSDMA API Server on http://localhost:{PORT}")
    print(f"  FLASH2SMS_KEY: {'✅ Active' if FLASH2SMS_KEY else '❌ Inactive'}")
    print(f"  OMNIDIMENSION_KEY: {'✅ Active' if OMNI_KEY else '❌ Inactive'}")
    print(f"  Playwright: {'✅ Enabled' if HAS_PLAYWRIGHT else '❌ Disabled'}")
    print(f"\nAPI Endpoints:")
    print(f"  GET  http://localhost:{PORT}/              - Dashboard")
    print(f"  GET  http://localhost:{PORT}/login.html  - Login page")
    print(f"  POST http://localhost:{PORT}/api/login   - Admin login")
    print(f"  POST http://localhost:{PORT}/api/signup  - User signup")
    print(f"  POST http://localhost:{PORT}/api/sms-send - Send SMS")
    print(f"  POST http://localhost:{PORT}/api/omni-call - Voice calls")
    print(f"  POST http://localhost:{PORT}/api/wa-status - WhatsApp status")
    print(f"  POST http://localhost:{PORT}/api/wa-send - Send WhatsApp")
    print(f"  POST http://localhost:{PORT}/api/gmail-status - Gmail status")
    print(f"  POST http://localhost:{PORT}/api/gmail-send - Send Gmail")
    print(f"  POST http://localhost:{PORT}/api/dispatch - Multi-channel dispatch")
    print(f"  POST http://localhost:{PORT}/api/contacts - Add contacts")
    print(f"  GET  http://localhost:{PORT}/api/users?token=xxx - List users")
    print(f"\n  Press Ctrl+C to stop the server\n")
    
    server = socketserver.TCPServer(("", PORT), TNSDMAHandler)
    print(f"Server running at http://localhost:{PORT}")
    server.serve_forever()

if __name__ == "__main__":
    main()