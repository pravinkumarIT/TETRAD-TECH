#!/usr/bin/env python3
"""Manually place one AI-agent call through the local dashboard API."""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("number", help="destination phone number in international format")
    parser.add_argument(
        "--message",
        default="TNSDMA demo call. Please disregard.",
        help="spoken message for the call",
    )
    args = parser.parse_args()

    number = args.number.strip()
    if not number.startswith("+") or not number[1:].isdigit():
        parser.error("number must start with + and contain only digits after it")

    print("This will place a real AI-agent call to the number you entered.")
    try:
        confirmation = input("Type CALL to continue: ").strip()
    except EOFError:
        print("Call cancelled: interactive confirmation is required.", file=sys.stderr)
        return 1
    if confirmation != "CALL":
        print("Call cancelled.")
        return 1

    base = os.environ.get("TNSDMA_BASE_URL", "http://127.0.0.1:8787").rstrip("/")
    payload = json.dumps({
        "agentId": "288218",
        "numbers": [number],
        "message": args.message,
    }).encode()
    request = urllib.request.Request(
        base + "/api/omni-call",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            print("HTTP", response.status)
            print(response.read().decode("utf-8", errors="replace")[:1000])
    except urllib.error.HTTPError as error:
        print("Call request failed with HTTP", error.code, file=sys.stderr)
        print(error.read().decode("utf-8", errors="replace")[:500], file=sys.stderr)
        return 1
    except urllib.error.URLError as error:
        print("Could not reach the local dashboard:", error.reason, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
