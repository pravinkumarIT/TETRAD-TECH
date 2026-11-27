#!/usr/bin/env python3
import urllib.request
import urllib.error
import json
import time
import os
import sys
from pathlib import Path

base = 'http://localhost:8787'
dev_vars = {}
dev_vars_path = Path(__file__).with_name('.dev.vars')
if dev_vars_path.exists():
    for line in dev_vars_path.read_text(encoding='utf-8').splitlines():
        if line.strip() and not line.lstrip().startswith('#') and '=' in line:
            key, value = line.split('=', 1)
            dev_vars[key.strip()] = value.strip()
run_live_tests = os.environ.get('RUN_LIVE_PROVIDER_TESTS', '').lower() == 'true'
sms_number = os.environ.get('TEST_SMS_NUMBER', '').strip()
call_number = os.environ.get('TEST_CALL_NUMBER', '').strip()

# Test 1: GET main page
try:
    r = urllib.request.urlopen(base)
    print(f"GET main: Status {r.status}")
except Exception as e:
    print(f"GET main: Error - {e}")

# Test 2: POST /api/login
admin_email = dev_vars.get('ADMIN_EMAIL', '')
admin_password = dev_vars.get('ADMIN_PASSWORD', '')
if admin_email and admin_password:
    try:
        data = json.dumps({'email': admin_email, 'password': admin_password}).encode()
        req = urllib.request.Request(base + '/api/login', data=data, method='POST')
        req.add_header('Content-Type', 'application/json')
        r = urllib.request.urlopen(req, timeout=5)
        print(f"POST login: Status {r.status}, Body: {r.read().decode()[:100]}")
    except urllib.error.HTTPError as e:
        print(f"POST login: HTTP Error {e.code} - {e.read().decode()[:100]}")
    except Exception as e:
        print(f"POST login: Error - {e}")
else:
    print("POST login: Skipped (set ADMIN_EMAIL and ADMIN_PASSWORD in .dev.vars)")

# Test 3: POST /api/sms-send
if run_live_tests and sms_number:
    try:
        data = json.dumps({'numbers': [sms_number], 'message': 'hi'}).encode()
        req = urllib.request.Request(base + '/api/sms-send', data=data, method='POST')
        req.add_header('Content-Type', 'application/json')
        r = urllib.request.urlopen(req, timeout=15)
        print(f"POST sms-send: Status {r.status}, Body: {r.read().decode()[:200]}")
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"POST sms-send: HTTP Error {e.code} - {body[:200]}")
    except Exception as e:
        print(f"POST sms-send: Error - {e}")
else:
    print("POST sms-send: Skipped (set RUN_LIVE_PROVIDER_TESTS=true and TEST_SMS_NUMBER to send)")

# Test 4: POST /api/omni-call
if run_live_tests and call_number:
    try:
        data = json.dumps({'agentId': '288218', 'numbers': [call_number], 'message': 'hi'}).encode()
        req = urllib.request.Request(base + '/api/omni-call', data=data, method='POST')
        req.add_header('Content-Type', 'application/json')
        r = urllib.request.urlopen(req, timeout=15)
        print(f"POST omni-call: Status {r.status}, Body: {r.read().decode()[:200]}")
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"POST omni-call: HTTP Error {e.code} - {body[:200]}")
    except Exception as e:
        print(f"POST omni-call: Error - {e}")
else:
    print("POST omni-call: Skipped (set RUN_LIVE_PROVIDER_TESTS=true and TEST_CALL_NUMBER to call)")

# Test 5: POST /api/dispatch
if run_live_tests and sms_number:
    try:
        data = json.dumps({'channels': ['sms'], 'contactPhones': [sms_number], 'message': 'hi', 'sender': 'TNSDMA'}).encode()
        req = urllib.request.Request(base + '/api/dispatch', data=data, method='POST')
        req.add_header('Content-Type', 'application/json')
        r = urllib.request.urlopen(req, timeout=15)
        print(f"POST dispatch: Status {r.status}, Body: {r.read().decode()[:200]}")
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"POST dispatch: HTTP Error {e.code} - {body[:200]}")
    except Exception as e:
        print(f"POST dispatch: Error - {e}")
else:
    print("POST dispatch: Skipped (set RUN_LIVE_PROVIDER_TESTS=true and TEST_SMS_NUMBER to send)")

# Test 6: POST /api/wa-status
try:
    data = json.dumps({}).encode()
    req = urllib.request.Request(base + '/api/wa-status', data=data, method='POST')
    req.add_header('Content-Type', 'application/json')
    r = urllib.request.urlopen(req, timeout=5)
    print(f"POST wa-status: Status {r.status}, Body: {r.read().decode()[:100]}")
except urllib.error.HTTPError as e:
    body = e.read().decode()
    print(f"POST wa-status: HTTP Error {e.code} - {body[:100]}")
except Exception as e:
    print(f"POST wa-status: Error - {e}")

# Test 7: POST /api/gmail-status
try:
    data = json.dumps({}).encode()
    req = urllib.request.Request(base + '/api/gmail-status', data=data, method='POST')
    req.add_header('Content-Type', 'application/json')
    r = urllib.request.urlopen(req, timeout=5)
    print(f"POST gmail-status: Status {r.status}, Body: {r.read().decode()[:100]}")
except urllib.error.HTTPError as e:
    body = e.read().decode()
    print(f"POST gmail-status: HTTP Error {e.code} - {body[:100]}")
except Exception as e:
    print(f"POST gmail-status: Error - {e}")