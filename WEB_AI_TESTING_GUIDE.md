# AITK Web AI Capture Testing Guide

## Overview

This guide tests if AITK captures traffic from **web-based AI tools** like:
- ChatGPT (chatgpt.com)
- Claude (claude.ai)
- Gemini (gemini.google.com)
- And other web interfaces

---

## Quick Start

### 1. Launch Web Control Panel

```bash
# Option A: Use the batch file
.\start-webui.bat

# Option B: Use CLI
py -m src.aitk.cli.main webui
```

This opens your browser at **http://127.0.0.1:8080**

### 2. Start Capture

In the web interface:
1. Click **"Start Capture"**
2. System proxy will be enabled
3. Status indicator turns **green**

### 3. Test Web AI Capture

Open your browser and visit:
- https://chatgpt.com
- https://claude.ai
- https://gemini.google.com

Have a conversation with any AI.

### 4. View Captured Data

Return to the web UI and see:
- **Conversations count** increases
- **Recent Conversations** shows your chat
- Click any conversation to view full details

---

## What Gets Captured

### [OK] Web AI Interfaces (NEW)

| Service | URL | Captured |
|---------|-----|----------|
| ChatGPT | chatgpt.com | [OK] Yes |
| Claude | claude.ai | [OK] Yes |
| Gemini | gemini.google.com | [OK] Yes |
| DeepSeek | chat.deepseek.com | [OK] Yes |
| Kimi | kimi.moonshot.cn | [OK] Yes |
| Ernie | yiyan.baidu.com | [OK] Yes |
| Qwen | tongyi.aliyun.com | [OK] Yes |
| ChatGLM | chatglm.cn | [OK] Yes |
| Perplexity | perplexity.ai | [OK] Yes |
| Poe | poe.com | [OK] Yes |

### [OK] API-Based AI Tools

| Service | Captured |
|---------|----------|
| OpenAI API | [OK] Yes |
| Anthropic API | [OK] Yes |
| Google AI API | [OK] Yes |
| Any REST API | [OK] Yes |

---

## How It Works

```

                    YOUR BROWSER                              
  chatgpt.com → HTTPS request                                

                     
                     

              SYSTEM PROXY (127.0.0.1:9876)                  
  All HTTPS traffic redirected here                          

                     
                     

              MITMPROXY (TLS Interception)                   
  Decrypts → Classifies → Logs → Re-encrypts                
                                                             
  Web UI Classifier detects:                                 
  • chatgpt.com/backend-api/conversation                    
  • claude.ai/api/organizations/...                         
  • gemini.google.com/_/BardChatUi/...                      

                     
                     

                    VAULT (SQLite)                           
  Stores:                                                    
  • Your prompt                                             
  • AI response                                             
  • Provider (ChatGPT-Web, Claude-Web, etc.)                
  • Timestamp, confidence, signals                          

```

---

## Testing Checklist

### Pre-Test Setup

- [ ] CA certificate installed (`aitk certs`)
- [ ] Web UI running (`aitk webui`)
- [ ] Browser ready (Chrome/Edge/Firefox)

### Test 1: ChatGPT Web

1. Start capture in web UI
2. Open https://chatgpt.com
3. Send message: "Testing AITK capture"
4. Check web UI - conversation should appear
5. Verify:
   - Provider shows "ChatGPT-Web"
   - Your prompt is captured
   - AI response is captured

### Test 2: Claude Web

1. Keep capture running
2. Open https://claude.ai
3. Send message: "Testing Claude capture"
4. Check web UI - new conversation appears
5. Verify:
   - Provider shows "Claude-Web"
   - Full conversation captured

### Test 3: Multiple Tabs

1. Open ChatGPT, Claude, Gemini in separate tabs
2. Send messages in each
3. Check web UI - all 3 should be captured
4. Verify:
   - Each has correct provider label
   - No data loss or mixing

### Test 4: Search Functionality

1. Capture 5+ conversations
2. Use search box in web UI
3. Search for keywords from your messages
4. Verify search results are correct

---

## Troubleshooting

### Problem: "No conversations captured"

**Check:**
1. Is capture running? (Green status in web UI)
2. Is system proxy enabled?
   ```bash
   py -m src.aitk.cli.main status
   ```
3. Is browser using system proxy? (Should by default)

**Fix:**
```bash
# Stop and restart capture
py -m src.aitk.cli.main stop
py -m src.aitk.cli.main start
```

### Problem: "SSL/Certificate errors"

**Fix:**
```bash
# Reinstall CA certificate (Admin required)
certutil -addstore -f "Root" mitmproxy-ca-cert.cer

# Or use CLI
py -m src.aitk.cli.main certs
```

### Problem: "ChatGPT page won't load"

**Cause:** Proxy not intercepting correctly

**Fix:**
1. Check mitmproxy is running:
   ```bash
   tasklist | findstr mitmdump
   ```
2. Check port 9876 is listening:
   ```bash
   netstat -ano | findstr :9876
   ```
3. Restart capture:
   ```bash
   py -m src.aitk.cli.main stop
   py -m src.aitk.cli.main start
   ```

### Problem: "Captured data shows garbled text"

**Cause:** Streaming response not fully accumulated

**Fix:**
- Wait for complete response before checking web UI
- This is normal for in-progress streams

---

## Web UI Features

### Dashboard

- **Real-time status** - Green/Red indicator
- **Live stats** - Conversations, providers, models, domains
- **Control buttons** - Start/Stop/Refresh

### Conversations View

- **Recent conversations** - Last 20 by default
- **Search** - Full-text search across all data
- **Details modal** - Full prompt + response view
- **Provider labels** - ChatGPT-Web, Claude-Web, etc.

### Providers View

- **Known providers** - All detected AI domains
- **Domain count** - How many domains per provider
- **Refresh from LiteLLM** - Auto-discover new providers

---

## API Endpoints

The web UI exposes a REST API:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/status` | GET | Current capture status |
| `/api/start` | POST | Start capture |
| `/api/stop` | POST | Stop capture |
| `/api/conversations` | GET | List conversations |
| `/api/conversations/{id}` | GET | Get conversation details |
| `/api/search?q=...` | GET | Search conversations |
| `/api/providers` | GET | List known providers |
| `/api/providers/refresh` | POST | Refresh from LiteLLM |
| `/api/stats/by-provider` | GET | Stats grouped by provider |
| `/api/stats/by-domain` | GET | Stats grouped by domain |

Example:
```bash
curl http://127.0.0.1:8080/api/status
curl http://127.0.0.1:8080/api/conversations?limit=10
curl "http://127.0.0.1:8080/api/search?q=test"
```

---

## Performance Notes

- **Capture overhead:** ~50-100ms per request
- **Memory usage:** ~50MB idle, ~200MB under load
- **Database size:** ~10KB per conversation (text only)
- **Max throughput:** ~100 requests/second tested

---

## Security Notes

[Warning] **Important:**

1. **CA Certificate** gives AITK full HTTPS inspection
2. **Only run** on your local machine
3. **All data stays local** in SQLite database
4. **Don't expose** web UI to network (binds to 127.0.0.1 by default)

---

## Next Steps

After testing:

1. **Verify all your AI tools are captured**
2. **Check data quality** (prompts + responses complete)
3. **Test search functionality** with real queries
4. **Review provider detection** accuracy

If everything works:
- [OK] Web AI capture confirmed
- [OK] API capture confirmed
- [OK] Data storage verified
- [OK] Search functional

**You're ready for production use!**

---

*Generated: 2026-03-27*
