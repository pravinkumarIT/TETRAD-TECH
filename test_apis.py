#!/usr/bin/env python3
"""Test all TNSDMA API endpoints."""

import urllib.request
import urllib.error
import json
import time
import os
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

results = {}

# Test 1: GET main page
try:
    r = urllib.request.urlopen(base)
    results['get_main'] = f"Status: {r.status}, Length: {len(r.read())}"
except Exception as e:
    results['get_main'] = f"Error: {e}"

# Test 2: GET login.html
try:
    r = urllib.request.urlopen(base + '/login.html')
    results['get_login'] = f"Status: {r.status}"
except Exception as e:
    results['get_login'] = f"Error: {e}"

# Test 3: POST /api/login
admin_email = dev_vars.get('ADMIN_EMAIL', '')
admin_password = dev_vars.get('ADMIN_PASSWORD', '')
if admin_email and admin_password:
    try:
        data = json.dumps({'email': admin_email, 'password': admin_password}).encode()
        req = urllib.request.Request(base + '/api/login', data=data, method='POST')
        req.add_header('Content-Type', 'application/json')
        r = urllib.request.urlopen(req)
        results['post_login'] = f"Status: {r.status}, Body: {r.read().decode()[:200]}"
    except urllib.error.HTTPError as e:
        results['post_login'] = f"HTTP Error: {e.code} - {e.read().decode()[:200]}"
    except Exception as e:
        results['post_login'] = f"Error: {e}"
else:
    results['post_login'] = "Skipped: set ADMIN_EMAIL and ADMIN_PASSWORD in .dev.vars"

# Test 4: POST /api/sms-send
if run_live_tests and sms_number:
    try:
        data = json.dumps({'numbers': [sms_number], 'message': 'Test alert'}).encode()
        req = urllib.request.Request(base + '/api/sms-send', data=data, method='POST')
        req.add_header('Content-Type', 'application/json')
        r = urllib.request.urlopen(req)
        results['post_sms'] = f"Status: {r.status}, Body: {r.read().decode()[:200]}"
    except urllib.error.HTTPError as e:
        results['post_sms'] = f"HTTP Error: {e.code} - {e.read().decode()[:200]}"
    except Exception as e:
        results['post_sms'] = f"Error: {e}"
else:
    results['post_sms'] = "Skipped: set RUN_LIVE_PROVIDER_TESTS=true and TEST_SMS_NUMBER to send"

# Test 5: POST /api/omni-call
if run_live_tests and call_number:
    try:
        data = json.dumps({'agentId': '288218', 'numbers': [call_number], 'message': 'Test flood alert'}).encode()
        req = urllib.request.Request(base + '/api/omni-call', data=data, method='POST')
        req.add_header('Content-Type', 'application/json')
        r = urllib.request.urlopen(req)
        results['post_omni'] = f"Status: {r.status}, Body: {r.read().decode()[:200]}"
    except urllib.error.HTTPError as e:
        results['post_omni'] = f"HTTP Error: {e.code} - {e.read().decode()[:200]}"
    except Exception as e:
        results['post_omni'] = f"Error: {e}"
else:
    results['post_omni'] = "Skipped: set RUN_LIVE_PROVIDER_TESTS=true and TEST_CALL_NUMBER to call"

# Test 6: POST /api/wa-status
try:
    data = json.dumps({}).encode()
    req = urllib.request.Request(base + '/api/wa-status', data=data, method='POST')
    req.add_header('Content-Type', 'application/json')
    r = urllib.request.urlopen(req)
    results['post_wa_status'] = f"Status: {r.status}, Body: {r.read().decode()[:200]}"
except urllib.error.HTTPError as e:
    results['post_wa_status'] = f"HTTP Error: {e.code} - {e.read().decode()[:200]}"
except Exception as e:
    results['post_wa_status'] = f"Error: {e}"

# Test 7: POST /api/gmail-status
try:
    data = json.dumps({}).encode()
    req = urllib.request.Request(base + '/api/gmail-status', data=data, method='POST')
    req.add_header('Content-Type', 'application/json')
    r = urllib.request.urlopen(req)
    results['post_gm_status'] = f"Status: {r.status}, Body: {r.read().decode()[:200]}"
except urllib.error.HTTPError as e:
    results['post_gm_status'] = f"HTTP Error: {e.code} - {e.read().decode()[:200]}"
except Exception as e:
    results['post_gm_status'] = f"Error: {e}"

# Test 8: POST /api/dispatch
if run_live_tests and sms_number:
    try:
        data = json.dumps({'channels': ['sms'], 'contactPhones': [sms_number], 'message': 'Test', 'sender': 'TNSDMA'}).encode()
        req = urllib.request.Request(base + '/api/dispatch', data=data, method='POST')
        req.add_header('Content-Type', 'application/json')
        r = urllib.request.urlopen(req)
        results['post_dispatch'] = f"Status: {r.status}, Body: {r.read().decode()[:200]}"
    except urllib.error.HTTPError as e:
        results['post_dispatch'] = f"HTTP Error: {e.code} - {e.read().decode()[:200]}"
    except Exception as e:
        results['post_dispatch'] = f"Error: {e}"
else:
    results['post_dispatch'] = "Skipped: set RUN_LIVE_PROVIDER_TESTS=true and TEST_SMS_NUMBER to send"

# Test 9: GET /api/users
try:
    r = urllib.request.urlopen(base + '/api/users?token=invalid-test-token')
    results['get_users'] = f"Status: {r.status}, Body: {r.read().decode()[:200]}"
except urllib.error.HTTPError as e:
    results['get_users'] = f"HTTP Error: {e.code} - {e.read().decode()[:200]}"
except Exception as e:
    results['get_users'] = f"Error: {e}"

# Print results
print("=" * 60)
print("TNSDMA API TEST RESULTS")
print("=" * 60)
for test, result in results.items():
    print(f"\n[{test.upper()}]")
    print(f"  {result}")

# Summary
print("\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)
working = sum(1 for v in results.values() if 'Error' not in str(v).split('\n')[0] and 'HTTP Error' not in str(v))
total = len(results)
print(f"Working: {working}/{total}")
if working < total:
    print("Issues found - need server restart with API support")