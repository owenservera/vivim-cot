# Complete Detection System: API + Web Apps

**Date:** March 27, 2026  
**Subject:** Two-track AI detection architecture

---

## Summary

AITK uses **two complementary detection systems** to capture ALL AI conversations:

```
┌─────────────────────────────────────────────────────────────────┐
│              COMPLETE AI DETECTION SYSTEM                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Track 1: API Endpoints          Track 2: Web Applications     │
│  ─────────────────────           ─────────────────────────     │
│  • LiteLLM provider registry     • WebUI pattern matching      │
│  • 100+ API providers            • 20+ major web apps          │
│  • api.openai.com                • chatgpt.com                 │
│  • api.anthropic.com             • claude.ai                   │
│  • api.deepseek.com              • chat.deepseek.com           │
│  • Developer APIs                • Consumer web interfaces     │
│                                                                 │
│  BOTH tracks feed into the same classification engine          │
│  and store conversations in the same Vault.                    │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

---

## Why Two Tracks?

### Different Domains

```
API Endpoints                     Web Applications
─────────────────                 ────────────────
api.openai.com                    chatgpt.com
api.anthropic.com                 claude.ai
generativelanguage.googleapis.com gemini.google.com
api.deepseek.com                  chat.deepseek.com
api.moonshot.cn                   kimi.moonshot.cn
```

### Different URL Patterns

```
API Endpoints                     Web Applications
─────────────────                 ────────────────
/v1/chat/completions              /backend-api/conversation
/api/organizations/.../completion /api/organizations/.../completion
/v1/messages                      /app/_/ml
/api/chat                         /api/chat/send
```

### Different Data Structures

```
API Endpoints                     Web Applications
─────────────────                 ────────────────
OpenAI API:                       ChatGPT Web:
{                                 {
  "model": "gpt-4",                 "action": "next",
  "messages": [                     "messages": [
    {"role": "user",                {
      "content": "Hello"}             "author": {"role": "user"},
  ]                                   "content": {
}                                       "parts": ["Hello"]
                                      }
                                    }
                                  ],
                                  "conversation_id": "..."
                                }
```

**Conclusion:** API endpoints and web applications are **different products** with **different domains**, **different endpoints**, and **different data structures**. They require separate detection systems.

---

## Detection Coverage

### Track 1: API Endpoints (LiteLLM)

**Source:** [LiteLLM Provider Registry](https://github.com/BerriAI/litellm/blob/main/model_prices_and_context_window.json)

**Coverage:** 100+ API providers

**Examples:**
- OpenAI API (`api.openai.com`)
- Anthropic API (`api.anthropic.com`)
- Google AI API (`generativelanguage.googleapis.com`)
- Azure OpenAI (`openai.azure.com`)
- DeepSeek API (`api.deepseek.com`)
- Moonshot API (`api.moonshot.cn`)
- Baidu Ernie API (`aip.baidubce.com`)
- Alibaba Qwen API (`dashscope.aliyuncs.com`)
- Zhipu GLM API (`open.bigmodel.cn`)
- Cohere API (`api.cohere.ai`)
- Mistral API (`api.mistral.ai`)
- Groq API (`api.groq.com`)
- Perplexity API (`api.perplexity.ai`)
- ... and 90+ more

**Documentation:** [Provider Detection (LiteLLM)](./data-acquisition/06-provider-detection-litellm.md)

### Track 2: Web Applications (WebUI)

**Source:** [WebUI Pattern Definitions](../src/aitk/classifier_webui.py)

**Coverage:** 20+ major AI web applications

**Explicitly Supported:**

| Web App | Domain | Provider Label |
|---------|--------|----------------|
| ChatGPT | chatgpt.com, chat.openai.com | ChatGPT-Web |
| Claude | claude.ai | Claude-Web |
| Gemini | gemini.google.com | Gemini-Web |
| DeepSeek Chat | chat.deepseek.com | DeepSeek-Web |
| Kimi | kimi.moonshot.cn | Kimi-Web |
| Ernie | yiyan.baidu.com | Ernie-Web |
| Qwen | tongyi.aliyun.com | Qwen-Web |
| ChatGLM | chatglm.cn | ChatGLM-Web |
| Perplexity | perplexity.ai | Perplexity-Web |
| Poe | poe.com | Poe-Web |

**Generic Detection:** Unknown web apps detected via heuristics (path keywords, host keywords, body structure)

**Documentation:** [Web App Detection](./data-acquisition/07-web-app-detection.md)

---

## How It Works

### Combined Detection Flow

```
┌──────────────────────────────────────────────────────────────────────┐
│                    COMBINED DETECTION FLOW                           │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  User makes HTTPS request                                           │
│         │                                                            │
│         ▼                                                            │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  Track 1: Check API Endpoints (LiteLLM)                       │ │
│  │  ──────────────────────────────────────────                   │ │
│  │  • Is host in KNOWN_DOMAINS?                                  │ │
│  │  • api.openai.com, api.anthropic.com, etc.                    │ │
│  │  • If match → +15 points                                      │ │
│  │  • Continue classification                                    │ │
│  └───────────────────────────────────────────────────────────────┘ │
│         │                                                            │
│         │ No API match or low confidence                            │
│         ▼                                                            │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  Track 2: Check Web Apps (WebUI)                              │ │
│  │  ─────────────────────────────                                │ │
│  │  • Is host a known web app?                                   │ │
│  │  • chatgpt.com, claude.ai, gemini.google.com, etc.            │ │
│  │  • Does path match app pattern?                               │ │
│  │  • If match → Use app-specific extractor                      │ │
│  └───────────────────────────────────────────────────────────────┘ │
│         │                                                            │
│         │ No WebUI match                                            │
│         ▼                                                            │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  Track 3: Generic AI Detection                                │ │
│  │  ────────────────────────────                                 │ │
│  │  • Path keywords: /chat/, /conversation, /completion          │ │
│  │  • Host keywords: chat, ai, gpt, assistant                    │ │
│  │  • Body structure: messages, prompt, conversation_id          │ │
│  │  • Score-based classification                                 │ │
│  └───────────────────────────────────────────────────────────────┘ │
│         │                                                            │
│         ▼                                                            │
│  Classification Result                                              │
│  • is_ai: true/false                                                │
│  • confidence: 0.0-1.0                                              │
│  • provider: "OpenAI", "ChatGPT-Web", etc.                          │
│  • extracted_text: prompt + response                                │
│         │                                                            │
│         ▼                                                            │
│  Store in Vault                                                     │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

### Example Scenarios

#### Scenario 1: OpenAI API Request

```
Request: POST https://api.openai.com/v1/chat/completions

Detection:
  Track 1 (API): ✓ Match! api.openai.com in KNOWN_DOMAINS (+15 points)
  Track 2 (WebUI): Skip (already matched)
  
Result: AI detected via API track
Provider: OpenAI
Confidence: 0.95+
```

#### Scenario 2: ChatGPT Web Request

```
Request: POST https://chatgpt.com/backend-api/conversation

Detection:
  Track 1 (API): ✗ No match (chatgpt.com not in LiteLLM)
  Track 2 (WebUI): ✓ Match! chatgpt.com + /backend-api/conversation
  
Result: AI detected via WebUI track
Provider: ChatGPT-Web
Confidence: 0.95
```

#### Scenario 3: Unknown AI Web App

```
Request: POST https://chat.new-ai.com/api/chat/send
Body: {"message": "Hello!", "conversation_id": "123"}

Detection:
  Track 1 (API): ✗ No match
  Track 2 (WebUI): ✗ No explicit pattern
  Track 3 (Generic): 
    • Path: /chat/ (+3)
    • Path: /api/chat/send (+4)
    • Host: chat (+3)
    • Body: message field (+3)
    • Body: conversation_id field (+3)
    Total: 16 points → AI detected!
  
Result: AI detected via generic track
Provider: Unknown-Web(chat.new-ai.com)
Confidence: 0.80
```

---

## Code Integration

### In Capture Pipeline

```python
# src/aitk/capture/proxy.py

class UniversalAICapture:
    def __init__(self):
        self.classifier = AITrafficClassifier()      # Track 1: API
        self.webui_classifier = WebUIClassifier()    # Track 2: Web Apps
        self.vault = Vault()
    
    def request(self, flow):
        # Track 1: API detection
        api_result = self.classifier.classify_request(
            url=flow.request.path,
            host=flow.request.host,
            method=flow.request.method,
            headers=dict(flow.request.headers),
            body=flow.request.content or b"",
        )
        
        # Track 2: WebUI detection (if API didn't match)
        webui_result = None
        if not api_result.is_ai:
            webui_result = self.webui_classifier.classify(
                host=flow.request.host,
                path=flow.request.path,
                method=flow.request.method,
                headers=dict(flow.request.headers),
                body=flow.request.content or b"",
            )
        
        # Use whichever matched
        if api_result.is_ai:
            # Handle API detection
            logger.info(f"AI API detected: {api_result.provider_hint}")
            self._pending[flow.id] = api_result
        elif webui_result and webui_result.is_ai:
            # Handle WebUI detection
            logger.info(f"AI Web App detected: {webui_result.provider}")
            self._pending[flow.id] = webui_result
```

### Storage (Unified)

```python
# Both tracks store to the same Vault
self.vault.store_conversation(
    request_host=flow.request.host,
    request_url=flow.request.path,
    prompt_text=extracted_prompt,
    response_text=extracted_response,
    provider=result.provider_hint,  # "OpenAI" or "ChatGPT-Web"
    model=result.model_hint,
    confidence=result.confidence,
    signals=result.signals,
    is_streaming=result.is_streaming,
)
```

---

## Updating Detection

### Update API Providers (Track 1)

```bash
# Sync from LiteLLM (auto-runs every 24h)
aitk providers --refresh

# Force refresh
aitk providers --refresh --force

# View statistics
aitk providers --stats
```

### Update Web App Patterns (Track 2)

Edit `src/aitk/classifier_webui.py`:

```python
WEB_UI_PATTERNS = [
    # ... existing patterns
    {
        "hosts": ["new-ai-app.com"],
        "paths": [r"/api/chat/send"],
        "extractor": "_extract_new_app",
        "provider": "NewApp-Web",
    },
]
```

Then implement the extractor method.

---

## Detection Statistics

### Typical Distribution

```
┌────────────────────────────────────────────────────┐
│         Detection Source Distribution              │
├────────────────────────────────────────────────────┤
│                                                    │
│  API Endpoints (LiteLLM):     60-70%              │
│  Web Applications (WebUI):    20-30%              │
│  Generic Detection:           5-10%               │
│                                                    │
│  Top API Providers:                                │
│  • OpenAI API (api.openai.com)                     │
│  • Anthropic API (api.anthropic.com)               │
│  • Google AI API                                   │
│                                                    │
│  Top Web Apps:                                     │
│  • ChatGPT (chatgpt.com)                           │
│  • Claude (claude.ai)                              │
│  • Gemini (gemini.google.com)                      │
│                                                    │
└────────────────────────────────────────────────────┘
```

---

## Key Takeaways

### ✅ Complete Coverage

- **API Endpoints**: 100+ providers via LiteLLM
- **Web Applications**: 20+ major apps via WebUI patterns
- **Generic Detection**: Catches unknown apps via heuristics

### ✅ Automatic Updates

- **API list**: Auto-syncs from LiteLLM every 24 hours
- **Web patterns**: Manually maintained, but easy to add new apps
- **Generic**: Always improving with better heuristics

### ✅ Unified Storage

- Both tracks store to the same Vault
- Same search and export capabilities
- Same user experience regardless of source

### ✅ Future-Proof

- New API providers automatically detected via LiteLLM
- New web apps can be added via patterns
- Generic detection catches unknown apps

---

## References

- [Provider Detection (LiteLLM)](./data-acquisition/06-provider-detection-litellm.md)
- [Web App Detection](./data-acquisition/07-web-app-detection.md)
- [Request Classification](./data-acquisition/03-request-classification.md)
- [Pipeline Overview](./data-acquisition/00-pipeline-overview.md)
