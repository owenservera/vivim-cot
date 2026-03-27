# AI Web Application Detection

**Version:** 2.0.0  
**Last Updated:** March 2026  
**Status:** Production

---

## Overview

AITK detects AI traffic through **two complementary systems**:

| System | Detects | Source | Examples |
|--------|---------|--------|----------|
| **API Endpoints** | Developer APIs | LiteLLM registry | `api.openai.com`, `api.anthropic.com` |
| **Web Applications** | Consumer web apps | WebUI patterns | `chatgpt.com`, `claude.ai`, `gemini.google.com` |

This document covers **Web Application Detection** - identifying AI conversations from web interfaces.

### Why Separate Detection?

```
API Endpoints (LiteLLM)          Web Applications (WebUI)
────────────────────────         ────────────────────────
• Developer-facing               • Consumer-facing
• Standardized JSON structures   • Varying JSON structures
• Consistent URL patterns        • App-specific endpoints
• 100+ providers                 • 20+ major web apps
• Example: api.openai.com        • Example: chatgpt.com
```

**Key Point:** LiteLLM tracks **API endpoints** for developers. Web applications like ChatGPT, Claude.ai, and Gemini use **different domains and endpoints** that require separate detection.

---

## Architecture

### Two-Track Detection

```
┌─────────────────────────────────────────────────────────────────────┐
│                    DUAL DETECTION ARCHITECTURE                      │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  Incoming HTTPS Request                                             │
│         │                                                           │
│         ▼                                                           │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  Track 1: API Detection (LiteLLM)                             │ │
│  │  ─────────────────────────────────                            │ │
│  │  • Check against LiteLLM provider domains                     │ │
│  │  • api.openai.com, api.anthropic.com, etc.                    │ │
│  │  • 100+ API endpoints                                          │ │
│  │  • +15 points for known domain                                │ │
│  └───────────────────────────────────────────────────────────────┘ │
│         │                                                           │
│         │ No match or low confidence                                │
│         ▼                                                           │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  Track 2: Web App Detection (WebUI)                           │ │
│  │  ────────────────────────────────                             │ │
│  │  • Check against web app patterns                             │ │
│  │  • chatgpt.com, claude.ai, gemini.google.com, etc.            │ │
│  │  • 20+ major AI web applications                              │ │
│  │  • Custom extractors per app                                  │ │
│  └───────────────────────────────────────────────────────────────┘ │
│         │                                                           │
│         ▼                                                           │
│  Classification Result                                              │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Detection Flow

```
┌──────────────────────────────────────────────────────────────────────┐
│                      WEB APP DETECTION FLOW                          │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  1. Intercept HTTPS Request                                         │
│         │                                                            │
│         ▼                                                            │
│  2. Check Host Against Known Web Apps                               │
│         │                                                            │
│         ├─ Match Found ──▶ Use App-Specific Extractor               │
│         │                    • ChatGPT extractor                     │
│         │                    • Claude extractor                      │
│         │                    • Gemini extractor                      │
│         │                    • etc.                                  │
│         │                                                            │
│         └─ No Match ──▶ Generic Web AI Detection                    │
│                          • Path keywords                             │
│                          • Host keywords                             │
│                          • Body structure                            │
│                                                                      │
│         ▼                                                            │
│  3. Extract Prompt Text                                             │
│         │                                                            │
│         ▼                                                            │
│  4. Classify as AI (confidence score)                               │
│         │                                                            │
│         ▼                                                            │
│  5. Store Conversation                                              │
│         │                                                            │
│         ▼                                                            │
│  6. Extract Response from Server                                    │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Supported Web Applications

### Major AI Web Apps (Explicitly Supported)

| Application | Domain(s) | Provider Label |
|-------------|-----------|----------------|
| **ChatGPT** | chatgpt.com, chat.openai.com | ChatGPT-Web |
| **Claude** | claude.ai | Claude-Web |
| **Gemini** | gemini.google.com | Gemini-Web |
| **DeepSeek** | chat.deepseek.com | DeepSeek-Web |
| **Kimi** | kimi.moonshot.cn | Kimi-Web |
| **Ernie** | yiyan.baidu.com, chat.baidu.com | Ernie-Web |
| **Qwen** | tongyi.aliyun.com, qianwen.aliyun.com | Qwen-Web |
| **ChatGLM** | chatglm.cn | ChatGLM-Web |
| **Perplexity** | perplexity.ai, www.perplexity.ai | Perplexity-Web |
| **Poe** | poe.com | Poe-Web |

### Generic Detection

For unknown web apps, AITK uses heuristic detection:

- **Path keywords**: `/chat/`, `/conversation`, `/completion`, `/message`
- **Host keywords**: `chat`, `ai`, `gpt`, `assistant`, `copilot`, `bot`
- **Body fields**: `prompt`, `message`, `conversation_id`, `chat_id`

---

## WebUI Patterns

### Pattern Structure

```python
WEB_UI_PATTERNS = [
    {
        "hosts": ["chatgpt.com", "chat.openai.com"],
        "paths": [
            r"/backend-api/conversation$",
            r"/backend-api/lat/r$",
        ],
        "extractor": "_extract_chatgpt",
        "provider": "ChatGPT-Web",
    },
    # ... more patterns
]
```

### Pattern Components

| Component | Description | Example |
|-----------|-------------|---------|
| **hosts** | Domain names to match | `["chatgpt.com", "claude.ai"]` |
| **paths** | URL path regex patterns | `r"/backend-api/conversation$"` |
| **extractor** | Method to extract text | `"_extract_chatgpt"` |
| **provider** | Label for classification | `"ChatGPT-Web"` |

---

## App-Specific Extractors

### ChatGPT Web Extractor

```python
def _extract_chatgpt(self, body: bytes, headers: dict) -> tuple[str, str]:
    """
    ChatGPT web uses a specific JSON structure.
    
    Request body:
    {
      "action": "next",
      "messages": [
        {
          "id": "msg-123",
          "author": {"role": "user"},
          "content": {
            "content_type": "text",
            "parts": ["Hello, how are you?"]
          }
        }
      ],
      "conversation_id": "conv-456",
      "parent_message_id": "msg-789"
    }
    """
    data = json.loads(body)
    
    # Extract from messages array
    messages = data.get("messages", [])
    texts = []
    for msg in messages:
        content = msg.get("content", {})
        if isinstance(content, dict):
            parts = content.get("parts", [])
            for part in parts:
                if isinstance(part, str):
                    texts.append(part)
    
    conv_id = data.get("conversation_id", "")
    return "\n".join(texts), conv_id
```

### Claude Web Extractor

```python
def _extract_claude_web(self, body: bytes, headers: dict) -> tuple[str, str]:
    """
    Claude web uses organization-scoped API.
    
    Request body:
    {
      "prompt": "Hello, Claude!",
      "attachments": [],
      "conversation_uuid": "uuid-123"
    }
    """
    data = json.loads(body)
    
    prompt = data.get("prompt", "")
    conv_id = data.get("conversation_uuid", "")
    return prompt, conv_id
```

### Gemini Web Extractor

```python
def _extract_gemini_web(self, body: bytes, headers: dict) -> tuple[str, str]:
    """
    Gemini web uses protobuf-like encoding.
    Extract longest readable string from response.
    """
    text = body.decode("utf-8", errors="replace")
    
    # Find quoted strings (Gemini uses nested quotes)
    matches = re.findall(r'"([^"]{10,500})"', text)
    if matches:
        prompt = max(matches, key=len)
        return prompt, ""
    
    return "", ""
```

### Generic Web Extractor

```python
def _extract_generic_web(self, body: bytes, headers: dict) -> tuple[str, str]:
    """
    Fallback extractor for unknown web apps.
    Finds longest readable string in JSON body.
    """
    return self._fallback_text_extract(body), ""
```

---

## API Reference

### WebUIClassifier

```python
from aitk.classifier_webui import WebUIClassifier

# Initialize
classifier = WebUIClassifier()

# Classify request
match = classifier.classify(
    host="chatgpt.com",
    path="/backend-api/conversation",
    method="POST",
    headers={"content-type": "application/json"},
    body=b'{"messages": [...]}',
)

if match:
    print(f"Web UI detected: {match.provider}")
    print(f"Prompt: {match.prompt_text}")
    print(f"Confidence: {match.confidence}")
    print(f"Signals: {match.signals}")

# Classify response
response_text = classifier.classify_response(
    host="chatgpt.com",
    headers={"content-type": "text/event-stream"},
    body=b'data: {...}\n',
    is_streaming=True,
)
```

### Methods

#### `classify(host, path, method, headers, body)`

Check if request is from a known AI web UI.

**Returns:** `WebUIMatch` or `None`

```python
@dataclass
class WebUIMatch:
    is_ai: bool
    provider: str
    prompt_text: str
    response_text: str
    confidence: float
    conversation_id: str
    signals: list
```

#### `classify_response(host, headers, body, is_streaming)`

Extract response text from web UI response.

**Returns:** `str` (response text)

---

## Integration with Main Classifier

### Combined Detection Flow

```python
# In mitmproxy addon (capture/proxy.py)

def request(self, flow):
    # Track 1: API detection
    api_result = self.classifier.classify_request(
        url=flow.request.path,
        host=flow.request.host,
        method=flow.request.method,
        headers=dict(flow.request.headers),
        body=flow.request.content or b"",
    )
    
    # Track 2: Web UI detection (if API didn't match)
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
        pass
    elif webui_result and webui_result.is_ai:
        # Handle Web UI detection
        pass
```

### Storage Integration

```python
# Store Web UI conversation
if webui_result and webui_result.is_ai:
    vault.store_conversation(
        request_host=flow.request.host,
        request_url=flow.request.path,
        request_method=flow.request.method,
        request_headers=dict(flow.request.headers),
        request_body=flow.request.content or b"",
        response_status=flow.response.status_code,
        response_headers=dict(flow.response.headers),
        response_body=flow.response.content or b"",
        prompt_text=webui_result.prompt_text,
        response_text=response_text,
        provider=webui_result.provider,
        model="web-interface",
        confidence=webui_result.confidence,
        signals=webui_result.signals,
        is_streaming=False,
    )
```

---

## Adding New Web Apps

### Step 1: Identify Patterns

```bash
# Capture traffic from the web app
# Look for:
# 1. Domain name
# 2. API endpoint paths
# 3. Request body structure
# 4. Response structure
```

### Step 2: Add Pattern

```python
WEB_UI_PATTERNS = [
    # ... existing patterns
    {
        "hosts": ["new-ai-app.com"],
        "paths": [
            r"/api/chat/send",
            r"/api/conversation",
        ],
        "extractor": "_extract_new_app",
        "provider": "NewApp-Web",
    },
]
```

### Step 3: Implement Extractor

```python
def _extract_new_app(self, body: bytes, headers: dict) -> tuple[str, str]:
    """Extract prompt and conversation ID from new app."""
    try:
        data = json.loads(body)
        
        # Find prompt field
        prompt = data.get("prompt", "") or data.get("message", "")
        
        # Find conversation ID
        conv_id = data.get("conversation_id", "") or data.get("chat_id", "")
        
        return prompt, conv_id
        
    except Exception:
        return self._fallback_text_extract(body), ""
```

---

## Response Extraction

### Streaming Responses

```python
def _extract_webui_stream(self, body: bytes, host: str) -> str:
    """
    Extract text from web UI streaming response.
    
    Most web apps use Server-Sent Events (SSE):
    data: {"content": "Hello"}
    data: {"content": " World"}
    data: [DONE]
    """
    text = body.decode("utf-8", errors="replace")
    full_text = []
    
    for line in text.split("\n"):
        if line.startswith("data: "):
            data_str = line[6:]
            if data_str == "[DONE]":
                continue
            
            try:
                data = json.loads(data_str)
                # Try common response fields
                for field in ["content", "text", "result", "message", "delta"]:
                    val = data.get(field, "")
                    if isinstance(val, str):
                        full_text.append(val)
                        break
            except json.JSONDecodeError:
                continue
    
    return "".join(full_text)
```

### Non-Streaming Responses

```python
def _extract_webui_response_body(self, body: bytes, host: str) -> str:
    """Extract text from non-streaming web UI response."""
    try:
        data = json.loads(body)
        
        # Try common response fields
        for field in ["response", "result", "content", "text", "message"]:
            val = data.get(field)
            if isinstance(val, str):
                return val
        
        # Handle nested structures
        message = data.get("message", {})
        if isinstance(message, dict):
            content = message.get("content", {})
            if isinstance(content, dict):
                parts = content.get("parts", [])
                return "\n".join(str(p) for p in parts if isinstance(p, str))
                
    except Exception:
        pass
    
    return self._fallback_text_extract(body)
```

---

## Generic Web AI Detection

For unknown web apps, AITK uses heuristic detection:

```python
def _detect_generic_webui(self, host, path, headers, body):
    """Detect AI web apps we don't explicitly know about."""
    
    score = 0
    signals = []
    
    # Path keywords
    web_path_keywords = [
        (r"/chat/", 3),
        (r"/conversation", 4),
        (r"/completion", 5),
        (r"/message", 3),
        (r"/generate", 4),
        (r"/stream", 3),
        (r"/backend-api/", 5),
    ]
    
    for pattern, points in web_path_keywords:
        if re.search(pattern, path, re.IGNORECASE):
            score += points
            signals.append(f"path:{pattern}(+{points})")
    
    # Host keywords
    for kw in ["chat", "ai", "gpt", "assistant", "copilot", "bot"]:
        if kw in host:
            score += 3
            signals.append(f"host_keyword:{kw}(+3)")
            break
    
    # Body structure
    try:
        data = json.loads(body)
        if isinstance(data, dict):
            chat_fields = {
                "prompt", "message", "query", "text", "content",
                "messages", "input", "conversation_id", "chat_id"
            }
            matched = chat_fields.intersection(data.keys())
            if matched:
                score += len(matched) * 3
                signals.append(f"body_fields:{matched}(+{len(matched) * 3})")
    except Exception:
        pass
    
    # Threshold for generic detection
    if score >= 8:
        return WebUIMatch(
            is_ai=True,
            provider=f"Unknown-Web({host})",
            prompt_text=extracted_text,
            response_text="",
            confidence=min(score / 20.0, 0.9),
            conversation_id="",
            signals=signals,
        )
    
    return None
```

---

## Examples

### ChatGPT Web Detection

```
Request:
POST https://chatgpt.com/backend-api/conversation
Content-Type: application/json

{
  "action": "next",
  "messages": [
    {
      "id": "msg-123",
      "author": {"role": "user"},
      "content": {
        "content_type": "text",
        "parts": ["Explain quantum computing"]
      }
    }
  ],
  "conversation_id": "conv-456"
}

Detection:
✓ Host match: chatgpt.com
✓ Path match: /backend-api/conversation
✓ Extractor: _extract_chatgpt
✓ Prompt: "Explain quantum computing"
✓ Provider: ChatGPT-Web
✓ Confidence: 0.95
```

### Claude Web Detection

```
Request:
POST https://claude.ai/api/organizations/org-123/chat_conversations/conv-456/completion
Content-Type: application/json

{
  "prompt": "What is machine learning?",
  "attachments": []
}

Detection:
✓ Host match: claude.ai
✓ Path match: /api/organizations/.+/chat_conversations/.+/completion
✓ Extractor: _extract_claude_web
✓ Prompt: "What is machine learning?"
✓ Provider: Claude-Web
✓ Confidence: 0.95
```

### Unknown Web App (Generic Detection)

```
Request:
POST https://chat.new-ai-app.com/api/chat/send
Content-Type: application/json

{
  "message": "Hello!",
  "conversation_id": "123"
}

Detection:
✓ Path keyword: /chat/ (+3)
✓ Path keyword: /api/chat (+4)
✓ Host keyword: chat (+3)
✓ Body field: message (+3)
✓ Body field: conversation_id (+3)
Total: 16 points
✓ Provider: Unknown-Web(chat.new-ai-app.com)
✓ Confidence: 0.80
```

---

## Troubleshooting

### Web App Not Detected

**Symptoms:**
- Using ChatGPT/Claude/Gemini web but no capture
- API detection working, web detection not working

**Diagnosis:**
```bash
# Check if web app is in known patterns
grep -r "chatgpt.com" src/aitk/classifier_webui.py

# Check logs for webui_match signals
grep "webui_match" ~/.aitk/logs/*.log
```

**Solutions:**
1. Ensure you're using the official domain (e.g., `chatgpt.com` not `chat.openai.com`)
2. Check if the app uses a different endpoint pattern
3. Add custom pattern if needed

### Prompt Not Extracted

**Symptoms:**
- Conversation captured but prompt_text is empty

**Diagnosis:**
```bash
# Check request body structure
# Compare with extractor expectations
```

**Solutions:**
1. Web app may have changed its API structure
2. Update extractor to match new structure
3. Check for encrypted/obfuscated payloads

---

## References

- [Request Classification](./03-request-classification.md)
- [Provider Detection (LiteLLM)](./06-provider-detection-litellm.md)
- [Pipeline Overview](./00-pipeline-overview.md)
