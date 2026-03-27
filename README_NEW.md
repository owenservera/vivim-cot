# AITK - AI Traffic Data Sovereignty Toolkit

Capture and store ALL your AI conversations. Works with ANY provider - OpenAI, Anthropic, Google, Qwen, Kimi, Ernie, DeepSeek, and **ANY FUTURE provider**.

---

## [Quick] Quick Start

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 2: Launch Web UI

```batch
start-webui.bat
```

Browser opens automatically to `http://127.0.0.1:8081`

### Step 3: Install Certificate (One Click)

1. Click **"Wrench Install Certificate"** in Web UI
2. Click **"Yes"** on UAC prompt
3. **Close ALL browser windows completely** (check Task Manager!)
4. Re-open browser

**Firefox users:** Click **"[Firefox] Firefox Instructions"** for manual import steps.

### Step 4: Start Capture

1. Click **"[Start] Start Capture"** in Web UI
2. Status shows "[Green] Capturing"

### Step 5: Use AI Websites

Visit any AI site:
- https://chat.openai.com (ChatGPT)
- https://claude.ai (Claude)
- https://gemini.google.com (Gemini)
- https://chat.deepseek.com (DeepSeek)
- Any other AI site!

**No certificate warnings!** [OK]

### Step 6: View Your Conversations

Return to Web UI to see all captured conversations. Search, filter, and export your AI history.

---

## Clipboard What is AITK?

AITK sits between your browser and AI providers, capturing all conversations:

```
Your Browser → AITK Proxy → AI Provider (OpenAI, Anthropic, etc.)
                ↓
          Stores in SQLite Vault
```

**Key features:**
- [OK] Works with **ANY** AI provider (known or unknown)
- [OK] Detects AI traffic by **structure**, not provider lists
- [OK] All data stays **local** on your machine
- [OK] Full-text search across all conversations
- [OK] Modern Web UI for all operations
- [OK] One-click certificate installation

---

## [Target] Web UI Features

### Dashboard
- Real-time capture status
- Certificate status with hash verification
- Conversation statistics
- Provider distribution charts

### Certificate Management
| Button | Action |
|--------|--------|
| Wrench Install Certificate | Install to all Windows stores (with UAC elevation) |
| [Reset] Reset & Reinstall | Complete reset: remove + delete + regenerate |
| Wastebasket Uninstall | Remove from all stores (preserves files) |
| [Firefox] Firefox Instructions | Built-in manual import guide |

### Conversation Browser
- Recent conversations list
- Full-text search
- View full conversation details
- Filter by provider/model

### Statistics
- Conversations by provider
- Conversations by domain
- Token/character counts
- Time-based analytics

---

## HammerWrench Command Line Interface

Also available via CLI:

```bash
# Start capture
aitk start

# View recent conversations
aitk recent

# Search
aitk search "your query"

# Show full conversation
aitk show <conversation-id>

# List providers
aitk providers

# Launch Web UI
aitk webui

# Stop capture
aitk stop
```

---

## [Folder] Project Structure

```
TOOLKIT/
 src/aitk/
    classifier.py       # AI traffic classifier
    classifier_webui.py # Web UI detection
    vault.py            # SQLite storage
    cert_manager.py     # Certificate management
    capture/
       proxy.py        # mitmproxy addon
    webui/
       app.py          # FastAPI server
       frontend.py     # Web UI frontend
    cli/
        main.py         # CLI
 start-webui.bat         # Web UI launcher
 install-cert-complete.bat  # Cert installer
 requirements.txt
 Docs/
     WEBUI_CERTIFICATE_MANAGEMENT.md
     CERTIFICATE_INSTALLATION_GUIDE.md
     USER_JOURNEY_WEBUI.md
     WEBUI_FIX_SOLUTION.md
```

---

## Locked Security & Privacy

- **Local only** - All data stored in local SQLite database
- **No external transmission** - AITK doesn't send your data anywhere
- **Transparent** - All captured data visible in Web UI
- **Your control** - Uninstall certificates anytime
- **Export** - Download your data in JSONL/JSON format

**To uninstall:**
- Web UI: Click "Wastebasket Uninstall"
- CLI: `aitk certs --uninstall`
- Manual: `certutil -delstore Root mitmproxy`

---

## [Target] Supported Providers

**API Providers:**
OpenAI, Anthropic, Google, Qwen/Alibaba, Kimi/Moonshot, Ernie/Baidu, Zhipu/GLM, DeepSeek, 01.AI/Yi, Cohere, Mistral, Together, Groq, Perplexity, Fireworks, Replicate, HuggingFace, xAI/Grok, SambaNova, Cerebras, and **ANY FUTURE provider**.

**Web UIs:**
ChatGPT, Claude.ai, Gemini, Kimi, Ernie, Qwen, ChatGLM, Poe, Perplexity, and more.

**Detection method:** Structural analysis of HTTP traffic (JSON fields, URL patterns, headers) - not provider enumeration.

---

## [Docs] Documentation

| Document | Purpose |
|----------|---------|
| `CERTIFICATE_INSTALLATION_GUIDE.md` | Detailed cert installation steps |
| `WEBUI_CERTIFICATE_MANAGEMENT.md` | Web UI certificate management |
| `USER_JOURNEY_WEBUI.md` | Complete user journey flow |
| `WEBUI_FIX_SOLUTION.md` | Technical architecture |
| `CERTIFICATE_FIX_SUMMARY.md` | Quick reference |

---

## [Bug] Troubleshooting

### "Your connection is not private" warning

**Solution:**
1. Launch Web UI
2. Click "Wrench Install Certificate"
3. Click "Yes" on UAC prompt
4. **Close ALL browser windows completely**
5. Check Task Manager for remaining processes
6. Re-open browser

See `CERTIFICATE_INSTALLATION_GUIDE.md` for details.

### Firefox shows warning

Firefox uses its own certificate store:
1. In Web UI, click "[Firefox] Firefox Instructions"
2. Follow the import steps
3. Restart Firefox

### Port 8080/8081 in use

```batch
set WEBUI_PORT=8082
start-webui.bat
```

### Can't install certificate

Make sure you:
1. Right-click and "Run as administrator"
2. Click "Yes" on UAC prompt
3. Have antivirus HTTPS scanning disabled (if applicable)

---

## [Quick] Advanced Usage

### Custom Port

```batch
set WEBUI_PORT=9000
start-webui.bat
```

### No Browser Auto-Open

```batch
start-webui.bat --no-browser
```

### Export Conversations

From Web UI or CLI:
```bash
aitk export --format json
aitk export --format jsonl
```

### Search Examples

```bash
# Search by keyword
aitk search "python code"

# Search by provider
aitk providers

# View by model
aitk show <conversation-id>
```

---

## BarChart API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/status` | GET | System status |
| `/api/certificates/check` | GET | Certificate status |
| `/api/certificates/install` | POST | Install certs |
| `/api/certificates/reset` | POST | Reset certs |
| `/api/start` | POST | Start capture |
| `/api/stop` | POST | Stop capture |
| `/api/conversations` | GET | List conversations |
| `/api/search?q=` | GET | Search |

---

## [CLI] Requirements

- Windows 10/11
- Python 3.10+
- mitmproxy
- Administrator privileges (for certificate installation)

---

## [Memo] License

MIT License

---

**Version:** 2.1.0  
**Last Updated:** 2026-03-27
