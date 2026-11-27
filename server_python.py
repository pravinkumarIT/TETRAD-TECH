#!/usr/bin/env python3
"""Custom Python server that handles both static files and API routes for TNSDMA dashboard."""

import http.server
import socketserver
import os
import json
import hashlib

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
        seed = { "users": [ { "id": "admin1", "role": "admin", "name": "Collector Admin", "email": admin_email, "pass": sha(admin_password), "phone": "", "created": int(__import__('time').time() * 1000) } ], "tokens": {} }
        with open(USERS_FILE, "w", encoding="utf8") as f:
            json.dump(seed, f, indent=1)
        return seed

def saveUsers(db):
    with open(USERS_FILE, "w", encoding="utf8") as f:
        json.dump(db, f, indent=1)

def sha(s):
    return hashlib.sha256(str(s).encode()).hexdigest()

def tok():
    import secrets
    return secrets.token_hex(24)

def userByToken(db, t):
    uid = db.get("tokens", {}).get(t)
    if uid:
        users = db.get("users", [])
        for u in users:
            if u.get("id") == uid:
                return u
    return None

def loadVars():
    kv = {}
    vars_path = os.path.join(os.getcwd(), ".dev.vars")
    try:
        with open(vars_path, "utf8") as f:
            for l in f:
                m = __import__('re').match(r"^\s*([^#=]+?)\s*=\s*(.+?)\s*$", l)
                if m:
                    kv[m[1].strip()] = m[2].strip()
    except:
        print("WARN: .dev.vars missing — API calls will fail. Copy .dev.vars.example first.")
    return kv

MIME = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".webp": "image/webp", ".png": "image/png", ".csv": "text/csv", ".txt": "text/plain" }

def send(res, code, body, content_type=None):
    ct = content_type or "application/json"
    res.writeHead(code, { "Content-Type": ct })
    res.end(body)

class TNSDMAHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        url = self.path
        if url.startswith("/api/users"):
            # Handle /api/users?token=xxx
            qs = __import__('urllib').parse.urlparse(url).query
            params = __import__('urllib').parse.parse_qs(qs)
            token = params.get("token", [None])[0]
            db = loadUsers()
            me = userByToken(db, token)
            if not me or me.get("role") != "admin":
                send(self.resp, 403, json.dumps({ "ok": False, "error": "admin only" }))
                return
            users = db.get("users", [])
            users_list = [ { "id": u["id"], "name": u["name"], "phone": u.get("phone",""), "email": u["email"], "lat": u.get("lat"), "lng": u.get("lng"), "lastSeen": u.get("lastSeen"), "created": u.get("created") } for u in users if u.get("role") == "user" ]
            send(self.resp, 200, json.dumps({ "ok": True, "users": users_list }))
            return
        
        # Static files
        p = url if url != "/" else "/index.html"
        fp = os.path.join(os.getcwd(), __import__('urllib').parse.unquote(p[1:]))
        if not fp.startswith(os.getcwd()) or not os.path.exists(fp) or os.path.isdir(fp):
            send(self.resp, 404, "not found", "text/plain")
            return
        if not p.startswith("/"):
            p = "/" + p
        ext = os.path.splitext(p)[1]
        send(self.resp, 200, open(fp, "rb").read(), MIME.get(ext, "application/octet-stream"))
    
    def do_POST(self):
        url = self.path
        # Read body
        content_len = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_len)
        try:
            body = json.loads(post_data.decode("utf-8"))
        except:
            body = {}
        
        VARS = loadVars()
        
        # Handle API routes
        if url.startswith("/api/"):
            # /api/login
            if url == "/api/login":
                email = body.get("email", "")
                password = body.get("password", "")
                db = loadUsers()
                u = db.get("users", []).find(lambda x: x.get("email") == email)
                if not u:
                    send(self.resp, 401, json.dumps({ "ok": False, "error": "Not registered — please sign up" }))
                elif sha(password) != u["pass"]:
                    send(self.resp, 401, json.dumps({ "ok": False, "error": "Wrong password" }))
                else:
                    t = tok()
                    db.setdefault("tokens", {})[t] = u["id"]
                    saveUsers(db)
                    send(self.resp, 200, json.dumps({ "ok": True, "token": t, "role": u["role"], "name": u["name"] }))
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
                    send(self.resp, 400, json.dumps({ "ok": False, "error": "name, phone, email, password required" }))
                    return
                if len(password) < 6:
                    send(self.resp, 400, json.dumps({ "ok": False, "error": "Password min 6 characters" }))
                    return
                db = loadUsers()
                if any(u.get("email") == email for u in db.get("users", [])):
                    send(self.resp, 400, json.dumps({ "ok": False, "error": "Email already registered — please login" }))
                    return
                u = { "id": "u" + str(int(__import__('time').time() * 1000)), "role": "user", "name": name, "phone": phone, "email": email, "pass": sha(password), "lat": lat or None, "lng": lng or None, "lastSeen": int(__import__('time').time() * 1000), "created": int(__import__('time').time() * 1000), "history": ([{ "lat": lat, "lng": lng, "t": int(__import__('time').time() * 1000) }] if lat else []) }
                db.setdefault("users", []).append(u)
                t = tok()
                db.setdefault("tokens", {})[t] = u["id"]
                saveUsers(db)
                send(self.resp, 200, json.dumps({ "ok": True, "token": t, "role": "user", "name": name }))
                return
            
            # /api/me
            if url == "/api/me":
                token = body.get("token") or self.headers.get("Authorization", "").replace("Bearer ", "")
                db = loadUsers()
                u = userByToken(db, token)
                if not u:
                    send(self.resp, 401, json.dumps({ "ok": False, "error": "session expired" }))
                    return
                safe = { k: v for k, v in u.items() if k != "pass" }
                send(self.resp, 200, json.dumps({ "ok": True, "user": safe }))
                return
            
            # /api/location
            if url == "/api/location":
                token = body.get("token") or self.headers.get("Authorization", "").replace("Bearer ", "")
                db = loadUsers()
                u = userByToken(db, token)
                if not u:
                    send(self.resp, 401, json.dumps({ "ok": False, "error": "session expired" }))
                    return
                u["lat"] = body.get("lat", u.get("lat"))
                u["lng"] = body.get("lng", u.get("lng"))
                u["lastSeen"] = int(__import__('time').time() * 1000)
                u["history"] = u.get("history", []) + [{"lat": body.get("lat"), "lng": body.get("lng"), "t": int(__import__('time').time() * 1000)}][-200:]
                saveUsers(db)
                send(self.resp, 200, json.dumps({ "ok": True }))
                return
            
            # /api/users (GET for list)
            if url == "/api/users":
                # This should be GET, handle it
                token = __import__('urllib').parse.parse_qs(__import__('urllib').parse.urlparse(self.path).query).get("token", [None])[0]
                db = loadUsers()
                me = userByToken(db, token)
                if not me or me.get("role") != "admin":
                    send(self.resp, 403, json.dumps({ "ok": False, "error": "admin only" }))
                    return
                users = db.get("users", [])
                users_list = [ { "id": u["id"], "name": u["name"], "phone": u.get("phone",""), "email": u["email"], "lat": u.get("lat"), "lng": u.get("lng"), "lastSeen": u.get("lastSeen"), "created": u.get("created") } for u in users if u.get("role") == "user" ]
                send(self.resp, 200, json.dumps({ "ok": True, "users": users_list }))
                return
            
            # /api/contacts
            if url == "/api/contacts":
                send(self.resp, 200, json.dumps({ "ok": True, "simulated": True, "saved": body }))
                return
            
            # /api/users (POST or other)
            send(self.resp, 404, json.dumps({ "ok": False, "error": "unknown endpoint" }))
            return
        
        # Static file fallback
        p = url if url != "/" else "/index.html"
        fp = os.path.join(os.getcwd(), __import__('urllib').parse.unquote(p[1:]))
        if not fp.startswith(os.getcwd()) or not os.path.exists(fp) or os.path.isdir(fp):
            send(self.resp, 404, "not found", "text/plain")
            return
        ext = os.path.splitext(p)[1]
        send(self.resp, 200, open(fp, "rb").read(), MIME.get(ext, "application/octet-stream"))
    
    def log_message(self, format, *args):
        pass  # Suppress logging

def main():
    PORT = 8787
    server = socketserver.TCPServer(("", PORT), TNSDMAHandler)
    print("TNSDMA Python Server with API support live at http://localhost:" + str(PORT))
    print("Open THAT url (not file://) so Trigger/ Send hit the real APIs.")
    server.serve_forever()

if __name__ == "__main__":
    main()