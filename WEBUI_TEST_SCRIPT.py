#!/usr/bin/env python3
"""
Quick test script to verify the new API endpoints work.
Run this after starting the backend to test the connection.
"""

import requests
import json

BASE_URL = "http://127.0.0.1:8080"


def test_endpoints():
    print("Testing AITK API Endpoints...")
    print("=" * 50)

    endpoints = [
        ("/api/status", "GET", "Basic status"),
        ("/api/state/system", "GET", "Enhanced system state (NEW)"),
        ("/api/providers/activity", "GET", "Provider activity (NEW)"),
        ("/api/diagnostics/health", "GET", "Diagnostics health (NEW)"),
        ("/api/providers", "GET", "Known providers"),
        ("/api/stats/by-provider", "GET", "Stats by provider"),
    ]

    for path, method, description in endpoints:
        url = BASE_URL + path
        try:
            if method == "GET":
                response = requests.get(url, timeout=5)

            status = "✓" if response.status_code == 200 else "✗"
            print(f"{status} {method} {path}")
            print(f"   {description}")
            print(f"   Status: {response.status_code}")

            if response.status_code == 200:
                data = response.json()
                if "capture" in data:
                    print(f"   Capture running: {data.get('capture', {}).get('is_running')}")
                if "proxy" in data:
                    print(f"   Proxy listening: {data.get('proxy', {}).get('is_listening')}")
                if "providers" in data:
                    print(f"   Provider count: {len(data.get('providers', []))}")
                if "overall_status" in data:
                    print(f"   Health: {data.get('overall_status')}")
            print()

        except requests.exceptions.ConnectionError:
            print(f"✗ {method} {path}")
            print(f"   ERROR: Could not connect - is the server running?")
            print()
        except Exception as e:
            print(f"✗ {method} {path}")
            print(f"   ERROR: {e}")
            print()

    print("=" * 50)
    print("Test complete!")


if __name__ == "__main__":
    test_endpoints()
