# AITK Windows Setup Guide

## Quick Start

### 1. Generate CA Certificate

Run this command to generate the mitmproxy CA certificate:

```bash
cd "C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT"
echo "" | mitmdump --set confdir=. -p 0 &
PID=$!
sleep 2
kill $PID 2>/dev/null
```

This creates these files in your project folder:
- `mitmproxy-ca.pem` - Private key (keep secret!)
- `mitmproxy-ca-cert.pem` - PEM format certificate
- `mitmproxy-ca-cert.cer` - DER format (for Windows)
- `mitmproxy-ca.p12` - PKCS12 format

### 2. Install CA Certificate (Requires Admin)

**Option A: Command Prompt (Run as Administrator)**
```cmd
cd C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT
certutil -addstore -f "Root" mitmproxy-ca-cert.cer
```

**Option B: Manual**
1. Double-click `mitmproxy-ca-cert.cer`
2. Click "Install Certificate"
3. Select "Local Machine" (requires admin)
4. Place in "Trusted Root Certification Authorities"

### 3. Run the CLI

```bash
cd "C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT"
py -m src.aitk.cli.main --help
```

### 4. Start Capture

```bash
py -m src.aitk.cli.main start
```

This will:
- Start mitmproxy on port 9876
- Set system proxy to 127.0.0.1:9876

### 5. Verify

```bash
py -m src.aitk.cli.main diagnose
```

---

## Data Storage

**Where captured data goes:**
- Location: `%LOCALAPPDATA%\aitk\vault.db`
- Example: `C:\Users\YourName\AppData\Local\aitk\vault.db`

The SQLite database contains:
- All AI prompts and responses
- Provider/model information
- Timestamps and confidence scores
- Full request/response data

---

## What URLs Are Captured

AITK uses **structural detection** - not a URL list. It detects AI traffic by analyzing JSON body structure.

**Built-in detection:**
- Any API using standard chat format (messages, max_tokens, temperature, etc.)
- Web UIs: chatgpt.com, claude.ai, gemini.google.com, chat.deepseek.com, kimi.moonshot.cn, yiyan.baidu.com, tongyi.aliyun.com, chatglm.cn

**Adding more providers:** Not needed! The structural approach works for ANY provider (even future ones) that uses the standard AI message format.

---

## Commands Reference

| Command | Description |
|---------|-------------|
| `py -m src.aitk.cli.main start` | Start capturing |
| `py -m src.aitk.cli.main stop` | Stop capturing |
| `py -m src.aitk.cli.main status` | Show statistics |
| `py -m src.aitk.cli.main recent` | Show recent conversations |
| `py -m src.aitk.cli.main search "query"` | Full-text search |
| `py -m src.aitk.cli.main providers` | Show detected providers |
| `py -m src.aitk.cli.main diagnose` | Run health checks |
| `py -m src.aitk.cli.main certs` | Install certificates |
| `py -m src.aitk.cli.main show <id>` | Show conversation details |