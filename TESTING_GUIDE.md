# AITK Testing Guide

## Overview

This guide walks you through testing the AITK capture pipeline **before** trusting it with real AI traffic.

---

## Quick Start

```bash
# 1. Run the test suite
py -m src.aitk.test_capture

# 2. Start mock AI server (simulates AI APIs)
py -m src.aitk.mock_server

# 3. Start capture
py -m src.aitk.cli.main start

# 4. Send test traffic
py -m src.aitk.mock_server --test

# 5. Check results
py -m src.aitk.cli.main status
py -m src.aitk.cli.main recent
```

---

## Test Components

### 1. Test Suite (`test_capture.py`)

**Purpose:** Validates every component of the capture pipeline.

**What it tests:**

| Phase | Tests |
|-------|-------|
| **Component** | Vault init, API classifier, Web UI classifier, Known domains |
| **Environment** | Port availability, mitmproxy installed, CA cert exists |
| **Integration** | Proxy startup, Traffic flow, AI detection, Vault storage, Shutdown |

**Usage:**

```bash
# Full test suite (starts proxy, sends traffic, verifies capture)
py -m src.aitk.test_capture

# Dry run (skip integration tests)
py -m src.aitk.test_capture --dry

# Vault tests only
py -m src.aitk.test_capture --vault
```

**Expected Output:**

```

          AITK CAPTURE TESTING TOOL


Starting tests at 2026-03-27 00:00:00...
Proxy port: 9876
Vault path: C:\Users\You\AppData\Local\aitk\vault.db

PHASE 1: COMPONENT TESTS

  [OK] Vault Initialization: Database accessible...
  [OK] API Classifier (OpenAI): Detected with 85% confidence...
  [OK] Web UI Classifier (ChatGPT): Detected ChatGPT-Web...
  [OK] Known Domain Detection: 8/8 domains detected...

PHASE 2: ENVIRONMENT TESTS

  [OK] Proxy Port Available: Port 9876 is free...
  [OK] mitmproxy Installed: mitmdump.exe found in PATH...
  [OK] CA Certificate: Found at C:\...\mitmproxy-ca-cert.pem...

PHASE 3: INTEGRATION TESTS

  [OK] Proxy Startup: Proxy running on port 9876...
  [OK] Traffic Flow: HTTP request successful (0.45s)...
  [OK] AI Detection: AI request intercepted...
  [OK] Vault Storage: Vault accessible (0 conversations)...
  [OK] Proxy Shutdown: Proxy terminated cleanly...


                    AITK CAPTURE TEST REPORT

  Tests Run:    11
  [OK] Passed:     11
  [Error] Failed:     0
  Duration:     15.3s


[Success] ALL TESTS PASSED! Ready to capture AI traffic.
```

---

### 2. Mock AI Server (`mock_server.py`)

**Purpose:** Simulates AI API responses without using real API keys.

**Why use it:**
- Test capture without spending money on API calls
- Verify detection logic works correctly
- Safe to share logs (no real conversations)
- Repeatable testing

**Endpoints:**

| Endpoint | Method | Simulates |
|----------|--------|-----------|
| `/v1/chat/completions` | POST | OpenAI, DeepSeek, Groq, etc. |
| `/v1/messages` | POST | Anthropic Claude |
| `/api/generate` | POST | Generic AI, Moonshot, Zhipu |
| `/health` | GET | Health check |
| `/logs` | GET | Request logs |

**Usage:**

```bash
# Start mock server
py -m src.aitk.mock_server
# Runs on http://127.0.0.1:9999

# Start on custom port
py -m src.aitk.mock_server --port 8888

# Send test requests (from another terminal)
py -m src.aitk.mock_server --test
```

**Example Test Request:**

```python
import urllib.request
import json

# Configure your AI SDK to use mock server
# OpenAI Python SDK example:
from openai import OpenAI

client = OpenAI(
    base_url="http://127.0.0.1:9999/v1",
    api_key="mock-key-not-needed"
)

response = client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "Hello!"}]
)

print(response.choices[0].message.content)
# Output: "This is a MOCK AI response for testing AITK capture..."
```

---

## Complete Test Workflow

### Step 1: Stop Any Running Proxy

```bash
py -m src.aitk.cli.main stop
```

### Step 2: Run Test Suite

```bash
py -m src.aitk.test_capture
```

**If tests fail:**
- Read the error messages
- Check the "Troubleshooting" section below
- Fix issues before proceeding

### Step 3: Start Mock Server

```bash
# Terminal 1
py -m src.aitk.mock_server
# Leave this running
```

### Step 4: Start Capture

```bash
# Terminal 2
py -m src.aitk.cli.main start
```

### Step 5: Send Test Traffic

```bash
# Terminal 3 (or use the --test flag)
py -m src.aitk.mock_server --test
```

### Step 6: Verify Capture

```bash
# Check statistics
py -m src.aitk.cli.main status

# View captured conversations
py -m src.aitk.cli.main recent

# See full conversation
py -m src.aitk.cli.main show <conversation-id>

# Search captured data
py -m src.aitk.cli.main search "mock"
```

### Step 7: Stop Everything

```bash
py -m src.aitk.cli.main stop
# Mock server stops with Ctrl+C
```

---

## Troubleshooting

### Test: "Port 9876 is already in use"

**Cause:** Previous proxy instance didn't shut down cleanly.

**Fix:**
```bash
# Kill any running mitmproxy
taskkill /F /IM mitmdump.exe
taskkill /F /IM mitmproxy.exe

# Or use AITK
py -m src.aitk.cli.main stop
```

### Test: "mitmdump.exe not found"

**Cause:** mitmproxy not installed or not in PATH.

**Fix:**
```bash
# Install mitmproxy
pip install mitmproxy

# Verify installation
mitmdump.exe --version
```

### Test: "CA certificate not found"

**Cause:** mitmproxy CA certificate hasn't been generated.

**Fix:**
```bash
# Generate CA certificate
cd C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT
echo "" | mitmdump --set confdir=. -p 0
# Wait 2 seconds, then Ctrl+C

# Or install via AITK (requires admin)
py -m src.aitk.cli.main certs
```

### Test: "SSL/Certificate error"

**Cause:** Your system doesn't trust the mitmproxy CA.

**Fix (Windows):**
```cmd
# Run as Administrator
certutil -addstore -f "Root" mitmproxy-ca-cert.cer
```

**Fix (set environment variables):**
```bash
$env:SSL_CERT_FILE="C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT\mitmproxy-ca-cert.pem"
$env:REQUESTS_CA_BUNDLE="C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT\mitmproxy-ca-cert.pem"
```

### Test: "Proxy crashed on startup"

**Cause:** Python import error or addon syntax error.

**Fix:**
```bash
# Check Python path
py -c "import sys; print(sys.path)"

# Test import manually
py -c "from aitk.capture.proxy import UniversalAICapture; print('OK')"

# Check for syntax errors
py -m py_compile src\aitk\capture\proxy.py
```

### Test: "Request failed: Connection refused"

**Cause:** Proxy not listening on expected port.

**Fix:**
```bash
# Check what's listening on port 9876
netstat -ano | findstr :9876

# Check proxy logs
type C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT\aitk_capture.log
```

### Test: "Vault accessible (0 conversations)"

**Cause:** Traffic flowing but not being stored.

**Check:**
1. Is classifier detecting AI traffic? Check proxy logs
2. Is vault path correct? Check `py -m src.aitk.cli.main status`
3. Are there database errors? Check vault.log

```bash
# Check vault log
type C:\Users\%USERNAME%\AppData\Local\aitk\logs\vault.log
```

---

## Advanced Testing

### Test Specific Provider Detection

```python
from aitk.classifier import AITrafficClassifier

classifier = AITrafficClassifier()

# Test Qwen detection
result = classifier.classify_request(
    url="/v1/chat/completions",
    host="dashscope.aliyuncs.com",
    method="POST",
    headers={"content-type": "application/json"},
    body=b'{"model":"qwen-max","messages":[{"role":"user","content":"test"}]}'
)

print(f"Detected: {result.is_ai}")
print(f"Provider: {result.provider_hint}")
print(f"Confidence: {result.confidence:.0%}")
```

### Test Web UI Detection

```python
from aitk.classifier_webui import WebUIClassifier

classifier = WebUIClassifier()

# Test ChatGPT web detection
result = classifier.classify(
    host="chatgpt.com",
    path="/backend-api/conversation",
    method="POST",
    headers={"content-type": "application/json"},
    body=b'{"messages":[{"role":"user","content":[{"parts":["Hello"]}]}]}'
)

print(f"Detected: {result.is_ai}")
print(f"Provider: {result.provider}")
print(f"Prompt: {result.prompt_text}")
```

### Test Vault Operations

```python
from aitk.vault import Vault

vault = Vault()

# Store test conversation
conv_id = vault.store_conversation(
    request_host="test.example.com",
    request_url="/v1/chat/completions",
    request_method="POST",
    request_headers={"content-type": "application/json"},
    request_body=b'{"test": "request"}',
    response_status=200,
    response_headers={"content-type": "application/json"},
    response_body=b'{"test": "response"}',
    prompt_text="Test prompt",
    response_text="Test response",
    provider="TestProvider",
    model="test-model",
    confidence=0.95,
    signals=["test_signal"],
    is_streaming=False
)

print(f"Stored: {conv_id}")

# Retrieve it
conv = vault.get_conversation(conv_id)
print(f"Retrieved: {conv['prompt_text']} -> {conv['response_text']}")
```

---

## Test Checklist

Before trusting AITK with real traffic:

- [ ] All component tests pass
- [ ] All environment tests pass
- [ ] All integration tests pass
- [ ] Mock server starts successfully
- [ ] Mock traffic is captured
- [ ] Captured data is queryable
- [ ] Search works correctly
- [ ] Export works correctly
- [ ] Proxy stops cleanly

---

## Performance Testing

### Throughput Test

```bash
# Send 100 concurrent requests
py -c "
import concurrent.futures
import urllib.request
import json

def send_request(i):
    data = json.dumps({'model': 'test', 'messages': [{'role': 'user', 'content': f'Message {i}'}]}).encode()
    req = urllib.request.Request('http://127.0.0.1:9999/v1/chat/completions', data=data, headers={'Content-Type': 'application/json'})
    try:
        urllib.request.urlopen(req, timeout=5)
        return 1
    except:
        return 0

with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
    results = list(executor.map(send_request, range(100)))

print(f'Success: {sum(results)}/100')
"
```

### Memory Test

```bash
# Monitor memory while capturing
py -c "
import psutil
import time

proxy_proc = None
for proc in psutil.process_iter(['pid', 'name']):
    if 'mitmdump' in proc.info['name']:
        proxy_proc = proc
        break

if proxy_proc:
    for _ in range(10):
        mem = proxy_proc.memory_info().rss / 1024 / 1024
        print(f'Memory: {mem:.1f} MB')
        time.sleep(1)
else:
    print('Proxy not running')
"
```

---

## Security Testing

### Verify No Data Leaves Your Machine

```bash
# Block outbound traffic during test
# Windows Firewall rule
netsh advfirewall firewall add rule name="AITK Test Block" dir=out action=block

# Run mock test - should still work (all local)
py -m src.aitk.mock_server --test

# Remove rule
netsh advfirewall firewall delete rule name="AITK Test Block"
```

### Verify TLS Interception

```bash
# Check certificate being used
py -c "
import ssl
import socket

context = ssl.create_default_context()
context.check_hostname = False
context.verify_mode = ssl.CERT_NONE

sock = socket.socket()
sock.connect(('127.0.0.1', 9876))
ssock = context.wrap_socket(sock, server_hostname='example.com')

cert = ssock.getpeercert()
print(f'Issuer: {cert[\"issuer\"]}')
print(f'Subject: {cert[\"subject\"]}')
# Should show mitmproxy, not real site cert
"
```

---

## Report Generation

After running tests, generate a report:

```bash
py -m src.aitk.test_capture > test_results.txt
type test_results.txt
```

---

## Support

If tests fail and troubleshooting doesn't help:

1. Check logs:
   - `aitk_capture.log` (proxy)
   - `vault.log` (database)
   - Test output

2. Verify system requirements:
   - Python 3.10+
   - mitmproxy 10.0+
   - Windows 10+

3. Check known issues in `ISSUE_REPORT.md`

---

*Last updated: 2026-03-27*
