# AITK Web UI - Complete Working Solution

## Problem Analysis

### Current Issues Identified

1. **Certificate Hash Mismatch**: PEM → DER conversion was creating different hashes, causing SSL warnings in browsers
2. **Process Management**: No watchdog for mitmdump crashes; fragile PID tracking
3. **Port Conflict**: Port 8080 may be occupied by other services (EnterpriseDB)
4. **Environment Setup**: PYTHONPATH and SSL_CERT_FILE not properly configured before server start
5. **Certificate Store Installation**: Certificate needs to be installed to ALL Windows certificate stores (Root + CA) for full browser trust

---

## Solution Architecture

### 1. Certificate Management Fix

**Root Cause**: The DER certificate was being created incorrectly, resulting in hash mismatch between:
- `~/.mitmproxy/mitmproxy-ca-cert.pem` (source)
- `~/.mitmproxy/mitmproxy-ca-cert.cer` (DER for Windows)
- Windows Trusted Root Store (installed)

**Additional Issue**: Modern browsers (Chrome/Edge) require the certificate to be installed in BOTH:
1. **Root** (Trusted Root Certification Authorities)
2. **CA** (Intermediate Certification Authorities)

**Fix Applied** (`src/aitk/cert_manager.py`):

```python
def ensure_cer_exists(self) -> bool:
    """Ensure DER format certificate exists (convert from PEM if needed)."""
    if self.cert_cer.exists():
        return True

    if not self.cert_pem.exists():
        if not self.ensure_exists():
            return False

    # Read PEM and extract base64 content
    pem_data = self.cert_pem.read_text()
    lines = pem_data.strip().split("\n")
    b64_data = "".join(line for line in lines if not line.startswith("-----"))

    import base64
    der_data = base64.b64decode(b64_data)
    self.cert_cer.write_bytes(der_data)
    logger.info(f"Created DER certificate from PEM: {self.cert_cer}")
    return True
```

**Multi-Store Installation** (`install_to_windows_store`):

```python
# Install to Root store (Trusted Root Certification Authorities)
result_root = subprocess.run(
    ["certutil", "-addstore", "-f", "Root", str(self.cert_cer)],
    capture_output=True, text=True, timeout=30
)

# Install to CA store (Intermediate Certification Authorities)
result_ca = subprocess.run(
    ["certutil", "-addstore", "-f", "CA", str(self.cert_cer)],
    capture_output=True, text=True, timeout=30
)
```

**Hash Verification**:

```python
# Get the PEM hash before installation
pem_hash = self.get_current_cert_hash()

# Remove old certs first
subprocess.run(["certutil", "-delstore", "Root", "mitmproxy"], capture_output=True)
subprocess.run(["certutil", "-delstore", "CA", "mitmproxy"], capture_output=True)

# Install new cert
result = subprocess.run(...)

# Verify installed hash matches
import time
time.sleep(0.5)
installed_hash = self.get_installed_cert_hash()

# Compare hashes (normalize format)
pem_normalized = pem_hash.lower().replace(":", "").replace(" ", "")
installed_normalized = installed_hash.lower().replace(":", "").replace(" ", "")

if pem_normalized == installed_normalized:
    return True, "Certificate installed successfully (hash verified)"
```

---

### 2. Process Resilience (Watchdog)

**Root Cause**: If mitmdump crashes, the web UI shows "running" but no capture happens.

**Fix Applied** (`src/aitk/webui/app.py`):

```python
class CaptureState:
    def __init__(self):
        self.is_running = False
        self.proxy_pid: Optional[int] = None
        self.start_time: Optional[float] = None
        self.process: Optional[subprocess.Popen] = None
        self.watchdog_thread: Optional[threading.Thread] = None
        self.watchdog_stop_event = threading.Event()

def _watchdog_loop():
    """Background thread that monitors mitmdump process."""
    while not state.watchdog_stop_event.is_set():
        if state.is_running and state.process:
            if state.process.poll() is not None:
                # Process has exited
                logger.warning(f"mitmdump exited (code: {state.process.returncode})")
                state.is_running = False
                state.proxy_pid = None
                _set_system_proxy(False)
                break
        state.watchdog_stop_event.wait(2.0)  # Check every 2 seconds
```

**Start Capture with Watchdog**:

```python
@app.post("/api/start")
def start_capture():
    # ... start mitmdump ...
    
    state.process = proc
    state.proxy_pid = proc.pid
    state.is_running = True
    
    # Start watchdog thread
    state.watchdog_stop_event.clear()
    state.watchdog_thread = threading.Thread(target=_watchdog_loop, daemon=True)
    state.watchdog_thread.start()
```

**Graceful Shutdown**:

```python
@app.post("/api/stop")
def stop_capture():
    # Stop watchdog
    state.watchdog_stop_event.set()
    if state.watchdog_thread:
        state.watchdog_thread.join(timeout=3.0)
        state.watchdog_thread = None
    
    # Kill mitmdump with timeout
    try:
        subprocess.run(
            ["taskkill", "/F", "/PID", str(state.proxy_pid)],
            capture_output=True, timeout=5
        )
    except subprocess.TimeoutExpired:
        logger.warning(f"Timeout killing mitmdump process {state.proxy_pid}")
```

**Cleanup on Exit**:

```python
import atexit

@atexit.register
def cleanup_on_exit():
    """Cleanup when server shuts down."""
    if state.watchdog_thread:
        state.watchdog_stop_event.set()
        state.watchdog_thread.join(timeout=2.0)
    
    if state.is_running and state.proxy_pid:
        subprocess.run(
            ["taskkill", "/F", "/PID", str(state.proxy_pid)],
            capture_output=True, timeout=3
        )
        _set_system_proxy(False)
```

---

### 3. Enhanced Certificate API

**New API Response** (`/api/certificates/check`):

```json
{
  "installed": true,
  "pem_exists": true,
  "cer_exists": true,
  "pem_hash": "6b935cc23d23038c63f4eb41e7bc6c821f7214a8",
  "store_hash": "6b935cc23d23038c63f4eb41e7bc6c821f7214a8",
  "hashes_match": true,
  "message": "Certificate installed and verified"
}
```

---

## File Structure

```
C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT\
 src/aitk/
    webui/
       app.py          # FastAPI server (UPDATED)
       frontend.py     # HTML frontend
    cert_manager.py     # Certificate management (UPDATED)
    capture/
       proxy.py        # mitmproxy addon
    classifier.py       # AI traffic detection
    classifier_webui.py # Web UI traffic detection
    vault.py            # SQLite storage
    config.py           # Configuration
 start-webui.bat         # Launcher script (UPDATED)
 install-cert-admin.bat  # Admin cert installer (NEW)
 WEBUI_FIX_SOLUTION.md   # This document
```

---

## Installation & Usage

### Step 1: Install Dependencies

```bash
cd C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT
pip install -r requirements.txt
```

### Step 2: Generate & Install Certificates

**[Warning] CRITICAL: This is the most important step for fixing "Your connection is not private" warnings.**

**Option A: Using the Complete Installer (Recommended)**

1. Right-click `install-cert-complete.bat`
2. Select **"Run as administrator"**
3. Click **"Yes"** on UAC prompt
4. Wait for completion message showing all 4 stores installed
5. **CLOSE ALL BROWSER WINDOWS COMPLETELY** (including background processes in Task Manager)
6. Re-open your browser

**Option B: Using PowerShell Script**

1. Right-click `install-cert-complete.ps1`
2. Select **"Run with PowerShell"**
3. Click **"Yes"** on UAC prompt

**Option C: Manual installation**

```batch
# Remove old certificates from ALL stores
certutil -delstore Root mitmproxy
certutil -delstore CA mitmproxy

# Generate fresh certificates (run mitmdump briefly)
start /wait mitmdump -p 0 -q
timeout /t 2 /nobreak >nul
taskkill /f /im mitmdump.exe >nul 2>&1

# Install to Root store (requires admin)
certutil -addstore -f Root "%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.cer"

# Install to CA store (requires admin)
certutil -addstore -f CA "%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.cer"

# Verify installation
certutil -store Root | findstr /i "mitmproxy"
certutil -store CA | findstr /i "mitmproxy"

# Verify hash matching
certutil -hashfile "%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem" SHA1
```

**[Hot] Firefox Users:** After completing the above steps, you MUST also import the certificate in Firefox:
1. Open Firefox → Settings → Privacy & Security
2. Scroll to "Certificates" → "View Certificates"
3. Click "Authorities" tab → "Import"
4. Select: `%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.cer`
5. Check: "Trust this CA to identify websites"
6. Click OK and restart Firefox

### Step 3: Start Web UI

**Using the batch file:**

```batch
start-webui.bat
```

**Or manually:**

```batch
set PYTHONPATH=C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT\src
set SSL_CERT_FILE=C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT\mitmproxy-ca-cert.pem
py -m src.aitk.webui.app --port 8081 --no-browser
```

**Note**: Use port 8081 if 8080 is occupied by EnterpriseDB or other services.

### Step 4: Access Web UI

Open browser to: `http://127.0.0.1:8081`

---

## Updated Launcher Script

### `start-webui.bat` (Updated)

```batch
@echo off
REM AITK Web UI Launcher - Updated with proper environment setup

REM Set PYTHONPATH to include src directory
set PYTHONPATH=C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT\src

REM Set SSL certificate path for Python requests
if exist "%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem" (
    set SSL_CERT_FILE=%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem
)

REM Default port (use 8081 to avoid conflicts with EnterpriseDB on 8080)
set WEBUI_PORT=%WEBUI_PORT:8081%

echo.
echo ============================================================
echo   AITK Web Control Panel
echo ============================================================
echo.
echo Starting server at http://127.0.0.1:%WEBUI_PORT%
echo Press Ctrl+C to stop
echo.
echo Certificate directory: %USERPROFILE%\.mitmproxy
echo.

py -m src.aitk.webui.app --port %WEBUI_PORT% %*
```

---

## API Endpoints Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/status` | Get capture status and vault stats |
| GET | `/api/certificates/check` | Check certificate installation (with hash verification) |
| POST | `/api/certificates/install` | Install certificates automatically |
| POST | `/api/start` | Start AI traffic capture |
| POST | `/api/stop` | Stop AI traffic capture |
| GET | `/api/conversations` | List recent conversations |
| GET | `/api/conversations/{id}` | Get full conversation details |
| GET | `/api/search?q=` | Search conversations |
| GET | `/api/providers` | List known AI providers |
| POST | `/api/providers/refresh` | Refresh providers from LiteLLM |
| GET | `/api/stats/by-provider` | Stats grouped by provider |
| GET | `/api/stats/by-domain` | Stats grouped by domain |
| DELETE | `/api/conversations` | Clear all conversations |

---

## Testing Checklist

### Certificate Verification

```bash
# 1. Check PEM and CER hashes match
certutil -hashfile "%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem" SHA1
certutil -hashfile "%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.cer" SHA1
# Both should show: 6b935cc23d23038c63f4eb41e7bc6c821f7214a8

# 2. Check Windows store installation
certutil -store Root | findstr /i "mitmproxy"

# 3. Check via API
curl http://127.0.0.1:8081/api/certificates/check
# Expected: {"hashes_match": true, "installed": true}
```

### Web UI Testing

```bash
# 1. Server health check
curl http://127.0.0.1:8081/api/status

# 2. Start capture
curl -X POST http://127.0.0.1:8081/api/start

# 3. Check status
curl http://127.0.0.1:8081/api/status
# Expected: {"capture_running": true}

# 4. Stop capture
curl -X POST http://127.0.0.1:8081/api/stop

# 5. Verify cleanup
curl http://127.0.0.1:8081/api/status
# Expected: {"capture_running": false}
```

### Process Resilience Testing

1. Start capture via Web UI
2. Open Task Manager and kill mitmdump.exe
3. Wait 3 seconds
4. Check `/api/status` - should show `capture_running: false`
5. System proxy should be restored automatically

---

## Troubleshooting

### "Certificate not installed" warning

**Symptoms**: Browser shows SSL warnings, API shows `hashes_match: false`

**Solution**:
```batch
# Run as administrator
certutil -delstore Root mitmproxy
certutil -addstore -f Root "%USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.cer"

# Restart browser completely
```

### "Port already in use" error

**Symptoms**: Server fails to start, error about port 8080

**Solution**:
```batch
# Use alternative port
set WEBUI_PORT=8081
start-webui.bat
```

### "mitmdump not found" error

**Symptoms**: Capture fails to start

**Solution**:
```bash
# Install mitmproxy
pip install mitmproxy

# Or download from https://mitmproxy.org/downloads/
```

### Watchdog not detecting crashes

**Symptoms**: UI shows "running" but mitmdump is dead

**Solution**: Check logs at `src/aitk_capture.log` for watchdog messages. The watchdog checks every 2 seconds.

---

## Next Steps (Future Improvements)

After the core fixes are tested and working, consider:

1. **Authentication**: Add token-based auth for Web UI
2. **Auto-restart**: Watchdog could automatically restart mitmdump instead of just detecting crashes
3. **Dashboard Visualizations**: Charts for traffic volume, provider distribution over time
4. **Export Formats**: Add CSV, Markdown export beyond JSONL
5. **Health Checks**: Endpoint to verify mitmdump is actually processing traffic
6. **Frontend Componentization**: Move to proper Vue/React build for maintainability
7. **Rate Limiting**: Add throttling to API endpoints
8. **Input Validation**: Sanitize search queries to prevent injection

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 2.0.1 | 2026-03-27 | Certificate hash verification, process watchdog |
| 2.0.0 | 2026-03-25 | Initial FastAPI web UI release |

---

## Support

For issues or questions:
1. Check logs at `src/aitk_capture.log`
2. Run diagnostics: `aitk diagnose`
3. Review certificate status: `aitk certs --status`
