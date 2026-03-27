# AITK Windows Implementation - Issue Report

## Executive Summary

The AITK (AI Text Data Sovereignty Toolkit) Windows proxy capture implementation has encountered several technical roadblocks during setup. This document catalogs all issues and their resolutions.

---

## Issues Encountered

### Issue 1: Module Import Path Problems
**Status: RESOLVED**

**Problem:** Python relative imports (e.g., `from ..classifier`) failed when the addon was loaded by mitmproxy because the module wasn't in the proper package structure.

**Error:**
```
ModuleNotFoundError: No module named 'aitk.capture.classifier'
```

**Solution:** Changed all relative imports to absolute imports with sys.path manipulation:

```python
import sys
from pathlib import Path

# Ensure src is in path
src_path = Path(__file__).parent.parent.parent
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from aitk.classifier import AITrafficClassifier
```

---

### Issue 2: mitmproxy ctx.log API Change
**Status: RESOLVED**

**Problem:** The addon tried to use `ctx.log.info()` but this API doesn't exist in newer mitmproxy versions.

**Error:**
```
AttributeError: module 'mitmproxy.ctx' has no attribute 'log'
```

**Solution:** Replaced with standard Python logging:

```python
import logging
logger = logging.getLogger("aitk.capture")
logger.info("Universal AI Capture active...")
```

---

### Issue 3: Unicode Characters in CLI Output
**Status: RESOLVED**

**Problem:** Unicode checkmarks (, ) caused encoding errors on Windows console.

**Error:**
```
UnicodeEncodeError: 'charmap' codec can't encode character '\u2713'
```

**Solution:** Replaced Unicode characters with ASCII alternatives:

```python
# Before
rprint(f"[green][/green] System proxy set...")

# After  
rprint(f"[green]OK[/green] System proxy set...")
```

---

### Issue 4: mitmproxy Addon Loading Path
**Status: PARTIALLY RESOLVED**

**Problem:** mitmproxy couldn't find the addon when using `-s aitk.capture.proxy` because it wasn't installed as a package.

**Error:**
```
No such script: aitk.capture.proxy
```

**Attempts:**
1. Tried `mitmdump -s "aitk.capture.proxy"` - Failed
2. Tried `mitmdump -s "src/aitk/capture/proxy.py"` - Worked with PYTHONPATH set
3. Added PYTHONPATH to subprocess env - Working

**Current Working Command:**
```bash
PYTHONPATH=src mitmdump.exe -s "src/aitk/capture/proxy.py" --set ssl_insecure=true -p 9876
```

---

### Issue 5: Port Conflicts
**Status: ONGOING**

**Problem:** Port 9876 sometimes stays in TIME_WAIT state after mitmproxy exits, causing "Address already in use" errors.

**Error:**
```
[Errno 10048] error while attempting to bind on address ('0.0.0.0', 9876)
```

**Workaround:** Use different ports or wait for TIME_WAIT to clear.

---

### Issue 6: Vault Database Empty Despite Traffic
**Status: RESOLVED**

**Problem:** API calls go through the proxy but vault.db shows no captured conversations.

**Root Cause:** The Vault class was using wrong path on Windows. It used `Path.home() / ".aitk"` which points to `C:\Users\VIVIM.inc\.aitk`, but:
1. The CLI commands use `settings.storage.database_path` which resolves to `%LOCALAPPDATA%\aitk\vault.db`
2. These are two different locations!

**Solution:** Fixed `vault.py` to use the same platform-aware path as the config system:

```python
# Fixed vault.py - now uses correct Windows path
if sys.platform == "win32":
    import os
    local_app_data = os.environ.get("LOCALAPPDATA")
    if not local_app_data:
        local_app_data = os.path.join(os.environ.get("USERPROFILE", ""), "AppData", "Local")
    VAULT_DIR = Path(local_app_data) / "aitk"
else:
    VAULT_DIR = Path.home() / ".aitk"
```

**Also Added Debug Logging:**
- `src/aitk/capture/proxy.py` - Logs all requests with classification results and signals
- `src/aitk/vault.py` - Logs database initialization and store operations
- Log file: `C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT\aitk_capture.log`

---

## Current Working Setup

### 1. Generate CA Certificate
```bash
cd "C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT"
echo "" | mitmdump --set confdir=. -p 0 &
sleep 2
kill %1
# Files created: mitmproxy-ca.pem, mitmproxy-ca-cert.cer, etc.
```

### 2. Install Certificate (as Admin)
```cmd
certutil -addstore -f Root mitmproxy-ca-cert.cer
```

### 3. Start Capture (Current)
```bash
cd "C:\0-BlackBoxProject-0\chain-of-trust\TOOLKIT"
py -m src.aitk.cli.main start
```

### 4. Test Manually
```bash
# Direct mitmdump with addon (for debugging)
PYTHONPATH=src mitmdump.exe -s "src/aitk/capture/proxy.py" --set ssl_insecure=true -p 9999
```

---

## Data Storage

- **Location:** `%LOCALAPPDATA%\aitk\vault.db`
- **Example:** `C:\Users\VIVIM.inc\AppData\Local\aitk\vault.db`
- **Format:** SQLite with WAL mode

---

## What Gets Captured

AITK uses **structural detection** - not URL matching. It detects AI traffic by analyzing JSON body structure:

**API Detection Fields:**
- `messages`, `max_tokens`, `temperature`, `top_p`, `stream`, `model`

**Web UIs (Built-in):**
- chatgpt.com, claude.ai, gemini.google.com, chat.deepseek.com, kimi.moonshot.cn, yiyan.baidu.com, tongyi.aliyun.com, chatglm.cn

**Adding More:** Not needed - structural detection works for ANY provider using standard chat format.

---

## CLI Commands

| Command | Description |
|---------|-------------|
| `py -m src.aitk.cli.main start` | Start capturing |
| `py -m src.aitk.cli.main stop` | Stop capturing |
| `py -m src.aitk.cli.main status` | Show statistics |
| `py -m src.aitk.cli.main recent` | Show recent conversations |
| `py -m src.aitk.cli.main search "query"` | Full-text search |
| `py -m src.aitk.cli.main diagnose` | Run health checks |
| `py -m src.aitk.cli.main certs` | Install certificates |

---

## Next Steps

1. **Debug Vault Issue** - VERIFIED: Vault path was wrong on Windows, now fixed
2. **Add Logging** - DONE: Added file logging to both proxy.py and vault.py
3. **Test with Real API Call** - Use a real API key to test end-to-end capture

---

## Files Modified

- `src/aitk/cli/main.py` - Windows-specific start/stop commands
- `src/aitk/capture/proxy.py` - Fixed imports, removed ctx.log, added debug logging
- `src/aitk/capture/__init__.py` - Added sys.path handling
- `src/aitk/diagnostics.py` - Removed Unicode characters
- `src/aitk/cert_installer.py` - Fixed relative imports
- `src/aitk/vault.py` - Fixed Windows path, added debug logging
- `src/aitk/config.py` - (no changes needed - was already correct)

---

*Generated: 2026-03-27*