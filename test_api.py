#!/usr/bin/env python3
"""
Test script for Phone Monitoring System API endpoints
Run this to verify the server is working correctly
"""

import requests
import json
import sys
import time

def test_health():
    """Test health endpoint"""
    try:
        response = requests.get('http://localhost:5000/health', timeout=5)
        if response.status_code == 200:
            data = response.json()
            print("✅ Health check passed")
            print(f"   Status: {data.get('status')}")
            print(f"   Clients: {data.get('connected_clients')}")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health check error: {e}")
        return False

def test_upload():
    """Test upload endpoint"""
    payload = {
        "device_name": "Test Device",
        "battery": 85,
        "latitude": 40.7128,
        "longitude": -74.0060,
        "device_model": "Test Model",
        "installed_apps": [
            {"package_name": "com.test.app", "app_name": "Test App", "version": "1.0"}
        ],
        "notifications": [
            {"app_name": "Test App", "title": "Test", "message": "Hello World"}
        ],
        "app_usage": [
            {"app_name": "Chrome", "duration": 3600}
        ]
    }

    headers = {'X-API-Key': 'your-secret-key-12345'}

    try:
        response = requests.post('http://localhost:5000/api/upload',
                               json=payload, headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            print("✅ Upload test passed")
            print(f"   Device ID: {data.get('device_id')}")
            print(f"   Stored notifications: {data.get('stored', {}).get('notifications')}")
            return True
        else:
            print(f"❌ Upload test failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Upload test error: {e}")
        return False

def test_get_device():
    """Test get device endpoint"""
    try:
        response = requests.get('http://localhost:5000/api/device', timeout=5)
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 'success' and data.get('device'):
                print("✅ Get device test passed")
                device = data['device']
                print(f"   Device: {device.get('device_name')}")
                print(f"   Battery: {device.get('battery')}%")
                return True
            else:
                print("✅ Get device test passed (no data yet)")
                return True
        else:
            print(f"❌ Get device test failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Get device test error: {e}")
        return False

def test_dashboard():
    """Test dashboard endpoint"""
    try:
        response = requests.get('http://localhost:5000/dashboard', timeout=5)
        if response.status_code == 200:
            print("✅ Dashboard test passed")
            return True
        else:
            print(f"❌ Dashboard test failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Dashboard test error: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 Testing Phone Monitoring System API")
    print("=" * 50)

    # Wait a moment for server to start
    print("⏳ Waiting for server to be ready...")
    time.sleep(2)

    tests = [
        ("Health Check", test_health),
        ("Dashboard", test_dashboard),
        ("Upload Data", test_upload),
        ("Get Device", test_get_device),
    ]

    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        print(f"\n🔍 Testing {test_name}...")
        if test_func():
            passed += 1

    print("\n" + "=" * 50)
    print(f"📊 Test Results: {passed}/{total} tests passed")

    if passed == total:
        print("🎉 All tests passed! Server is working correctly.")
        return 0
    else:
        print("⚠️  Some tests failed. Check server logs for details.")
        return 1

if __name__ == '__main__':
    sys.exit(main())