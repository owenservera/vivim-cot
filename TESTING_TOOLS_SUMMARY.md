# AITK Testing Tools - Summary

## Created Files

| File | Purpose |
|------|---------|
| `src/aitk/test_capture.py` | Comprehensive test suite |
| `src/aitk/mock_server.py` | Mock AI API server for safe testing |
| `TESTING_GUIDE.md` | Complete testing documentation |
| `TESTING_TOOLS_SUMMARY.md` | This file |

---

## Quick Start Testing

### 1. Run Test Suite

```bash
# Dry run (no proxy startup)
py -m src.aitk.test_capture --dry

# Full test suite (starts proxy, sends traffic)
py -m src.aitk.test_capture
```

### 2. Test with Mock AI Server

```bash
# Terminal 1: Start mock server
py -m src.aitk.mock_server

# Terminal 2: Start capture
py -m src.aitk.cli.main start

# Terminal 3: Send test traffic
py -m src.aitk.mock_server --test

# Check results
py -m src.aitk.cli.main status
py -m src.aitk.cli.main recent
```

---

## Test Suite Features

### Phase 1: Component Tests
- [OK] **Vault Initialization** - Database accessible and FTS working
- [OK] **API Classifier** - Detects OpenAI-format requests
- [OK] **Web UI Classifier** - Detects ChatGPT/Claude web traffic
- [OK] **Known Domain Detection** - Recognizes 8+ AI provider domains

### Phase 2: Environment Tests
- [OK] **Proxy Port Available** - Port 9876 not in use
- [OK] **mitmproxy Installed** - mitmdump.exe in PATH
- [OK] **CA Certificate** - mitmproxy CA cert exists

### Phase 3: Integration Tests
- [OK] **Proxy Startup** - mitmproxy starts with addon
- [OK] **Traffic Flow** - HTTP requests flow through proxy
- [OK] **AI Detection** - AI requests detected and classified
- [OK] **Vault Storage** - Data stored correctly
- [OK] **Proxy Shutdown** - Clean termination

---

## Mock Server Features

### Endpoints

| Endpoint | Method | Response |
|----------|--------|----------|
| `/v1/chat/completions` | POST | OpenAI-style JSON |
| `/v1/messages` | POST | Anthropic-style JSON |
| `/api/generate` | POST | Generic AI JSON |
| `/health` | GET | Server status |
| `/logs` | GET | Request history |

### Usage

```bash
# Start server
py -m src.aitk.mock_server --port 9999

# Send test requests
py -m src.aitk.mock_server --test

# Use with AI SDKs
from openai import OpenAI
client = OpenAI(
    base_url="http://127.0.0.1:9999/v1",
    api_key="mock-key"
)
```

---

## Current Test Results

```
Tests Run:    7
[OK] Passed:     6
[Error] Failed:     1

FAILED:
  • Proxy Port Available - Port 9876 is already in use
```

**Action Required:** Stop the existing proxy before running tests:

```bash
py -m src.aitk.cli.main stop
```

---

## Test Workflow Diagram

```

                    AITK TEST WORKFLOW                            


  
    1. STOP     
    Existing    
     Proxy      
  
         
         
  
    2. RUN      
    Test Suite  
    (dry run)   
  
         
         
  
    3. START    
    Mock AI     
     Server     
  
         
         
  
    4. START    
     Capture    
     Proxy      
  
         
         
  
    5. SEND     
    Test Traffic
  
         
         
  
    6. VERIFY   
     Capture    
     (status)   
  
         
         
  
    7. STOP     
    Everything  
  
```

---

## Troubleshooting Quick Reference

| Issue | Command to Fix |
|-------|----------------|
| Port in use | `py -m src.aitk.cli.main stop` |
| mitmproxy not found | `pip install mitmproxy` |
| CA cert missing | `echo \| mitmdump --set confdir=. -p 0` |
| SSL errors | `certutil -addstore -f "Root" mitmproxy-ca-cert.cer` |
| Import errors | Check PYTHONPATH includes `src` |

---

## Next Steps

1. **Stop existing proxy:**
   ```bash
   py -m src.aitk.cli.main stop
   ```

2. **Run full test suite:**
   ```bash
   py -m src.aitk.test_capture
   ```

3. **If all tests pass:**
   - Ready for real AI traffic capture
   - See `TESTING_GUIDE.md` for production use

4. **If tests fail:**
   - Read error messages
   - Check `TESTING_GUIDE.md` troubleshooting section
   - Review logs in `%LOCALAPPDATA%\aitk\logs\`

---

*Generated: 2026-03-27*
