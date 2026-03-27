# AITK Auto-Fix Features

## What's New

The AITK Web UI now **automatically detects and fixes** common configuration issues!

---

## HammerWrench Auto-Fix Features

### 1. Certificate Auto-Installation

**Problem:** Browser shows `ERR_CERT_AUTHORITY_INVALID` warnings

**Auto-Fix:**
- Web UI detects missing certificate
- Shows yellow "Certificate needed" indicator with **Fix** button
- Click **Fix** to auto-install certificate
- Installs to Python certifi (always works)
- Attempts Windows store installation (needs admin)

**Manual Fix (if auto fails):**
```cmd
# Run as Administrator
certutil -addstore -f "Root" mitmproxy-ca-cert.cer
```

---

### 2. CLI Auto-Configuration

When you run `aitk start`:
- [OK] Automatically checks certificates
- [OK] Installs to Python certifi
- [OK] Sets environment variables
- [OK] Warns if browser installation needed

**Output:**
```
Starting AI capture...
Checking certificates...
 Certificate already installed
 Mode: Proxy (Windows)
```

---

### 3. Web UI Status Indicators

**Header Bar Shows:**

| Indicator | Meaning | Action |
|-----------|---------|--------|
| [Green] Certificate OK | Certificate installed | None needed |
| [Yellow] Certificate needed + Fix button | Missing certificate | Click Fix |
| [Green] Capturing | Proxy running | All good |
| [Red] Stopped | Proxy stopped | Click Start |

---

## [Quick] How to Use

### Step 1: Launch Web UI
```bash
.\start-webui.bat
# or
py -m src.aitk.cli.main webui
```

### Step 2: Check Certificate Status
- Look at header bar
- If yellow "Certificate needed" → click **Fix**
- Wait for success message
- **Restart browser** if prompted

### Step 3: Start Capture
- Click **Start Capture** button
- Status turns green
- Ready to capture!

### Step 4: Test with ChatGPT
1. Visit https://chatgpt.com
2. Send a test message
3. Return to Web UI
4. See conversation appear!

---

## Wrench API Endpoints (New)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/certificates/check` | GET | Check certificate status |
| `/api/certificates/install` | POST | Install certificates |
| `/api/status` | GET | Now includes `certificate_installed` flag |

**Example:**
```bash
# Check certificate
curl http://127.0.0.1:3000/api/certificates/check

# Install certificate
curl -X POST http://127.0.0.1:3000/api/certificates/install
```

---

## Clipboard What Gets Installed

### Python certifi (Automatic)
- [OK] Always succeeds
- [OK] Python requests work
- [OK] CLI tools work
- [Warning] Browsers may still show warning

### Windows Root Store (Needs Admin)
- [OK] All browsers trust certificate
- [OK] No SSL warnings
- [OK] System-wide trust
- [Warning] Requires Administrator rights

### Environment Variables (Automatic)
- [OK] `SSL_CERT_FILE`
- [OK] `REQUESTS_CA_BUNDLE`
- [OK] `CURL_CA_BUNDLE`

---

## [Target] Expected Behavior

### First Time Setup

1. **Launch Web UI** → Yellow "Certificate needed" shows
2. **Click Fix** → Installs to Python certifi
3. **Alert shows** → "Restart browser for changes"
4. **Restart browser** → SSL warnings may still show
5. **Manual install** (optional) → Run certutil as Admin
6. **Restart browser again** → No more warnings!

### After Setup

1. **Launch Web UI** → Green "Certificate OK"
2. **Click Start Capture** → Proxy starts
3. **Browse AI tools** → Everything captured
4. **No warnings** → Certificate trusted

---

## [AITK] Quick Fix Commands

```bash
# Check certificate status
py -m src.aitk.cert_manager --check

# Install certificate
py -m src.aitk.cert_manager --install

# Auto-install if needed
py -m src.aitk.cert_manager --auto

# Full setup (certs + capture)
py -m src.aitk.cli.main start
```

---

## [Bug] Troubleshooting

### "Access Denied" on Install
- Certificate needs Admin rights
- Run: `Run as Administrator → certutil -addstore -f "Root" mitmproxy-ca-cert.cer`

### Browser Still Shows Warning
- Python certifi installed (good for Python apps)
- Browsers need Windows store installation
- Click through warning for testing (safe)

### Fix Button Does Nothing
- Check browser console for errors
- Try manual installation
- Restart Web UI

### Certificate Installed But Still Not Working
- **Restart browser completely** (all windows)
- Check Windows certificate store: `certutil -store Root`
- Look for "mitmproxy" in Trusted Root Certification Authorities

---

## BarChart Status Summary

| Component | Auto-Fix | Manual Fix Available |
|-----------|----------|---------------------|
| Certificate (Python) | [OK] Yes | N/A |
| Certificate (Windows) | [Warning] Needs Admin | `certutil` command |
| Proxy Configuration | [OK] Yes | Manual registry edit |
| Environment Variables | [OK] Yes | Manual `setx` commands |

---

*Generated: 2026-03-27*
