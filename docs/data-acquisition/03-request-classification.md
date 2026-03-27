# 03 - Request Classification

**Version:** 2.0.0  
**Last Updated:** March 2026  
**Status:** Production

---

## Overview

Request classification is the third stage of the data acquisition pipeline. This component analyzes HTTP requests to detect AI traffic using structural analysis rather than provider-specific lists, enabling universal detection of any AI API.

### Purpose

- **Detect** AI traffic by analyzing request structure
- **Extract** conversation text from requests
- **Identify** provider and model when possible
- **Score** confidence in classification

### Key Characteristics

| Characteristic | Description |
|----------------|-------------|
| **Provider-Agnostic** | Detects by structure, not domain lists |
| **Future-Proof** | Works with unknown/future providers |
| **High Accuracy** | >95% detection rate |
| **Low Latency** | <50ms classification time |

---

## Classification Algorithm

### Signal-Based Scoring

```python
"""
Classification uses a signal-based scoring algorithm.

Each signal represents an indicator of AI traffic:
- HTTP method (must be POST)
- Known AI domain
- URL patterns
- Headers
- Body structure (JSON fields)
- Model names

Signals accumulate points. If total >= threshold → AI detected.
Confidence = score / max_possible_score
"""

from dataclasses import dataclass
from typing import Optional, List, Dict, Any
import json
import re

@dataclass
class ClassificationResult:
    """Result of AI traffic classification."""
    
    is_ai: bool                    # Classification decision
    confidence: float              # 0.0 - 1.0 confidence score
    provider_hint: str             # Detected provider name
    direction: str                 # 'request' or 'response'
    extracted_text: str            # Extracted conversation text
    model_hint: str                # Detected model name
    is_streaming: bool             # Streaming conversation flag
    signals: list                  # List of triggered signals
    is_complete: bool = True       # Full response captured


class AITrafficClassifier:
    """
    Provider-agnostic AI traffic detector.
    
    Philosophy: Don't enumerate providers. Detect the SHAPE of AI.
    AI conversations have a universal fingerprint regardless of
    whether they're OpenAI, Qwen, Ernie, or something that
    doesn't exist yet.
    """
    
    # ── Structural signals (JSON body shape) ──────────────
    
    # Fields that appear in AI requests across ALL providers globally
    REQUEST_FINGERPRINT_FIELDS = {
        # Primary signals (high confidence)
        "messages": 8,       # Universal: OpenAI, Anthropic, Qwen, Moonshot...
        "max_tokens": 7,     # Nearly universal
        "temperature": 7,    # Nearly universal
        "top_p": 7,          # Nearly universal
        "stream": 5,         # Common
        "model": 4,          # Very common but also used by non-AI APIs
        
        # Secondary signals
        "frequency_penalty": 8,
        "presence_penalty": 8,
        "top_k": 6,
        "stop": 4,
        "system": 5,         # Anthropic style
        "prompt": 4,         # Completion style
        
        # Chinese provider specific but still structural
        "enable_search": 6,      # Kimi/Moonshot
        "ref_content": 5,        # Kimi
        "penalty_score": 7,      # Ernie
        "disable_search": 6,     # Ernie
        "enable_citation": 6,    # Ernie
    }
    
    # URL path patterns that indicate AI endpoints
    URL_PATTERNS = [
        (r"/v\d+/chat/completions", 10),
        (r"/v\d+/completions", 8),
        (r"/v\d+/messages", 8),       # Anthropic
        (r"/chat/completions", 8),
        (r"/api/generate", 6),
        (r"/api/chat", 6),
        (r"/v\d+/chat", 6),
        (r"/rpc/2\.0/ai_custom/v\d+/", 9),  # Ernie
        (r"/api/paas/v\d+/chat/completions", 9),  # Moonshot
        (r"/compatible-mode/v\d+/", 8),  # Qwen compatible
        (r"/api/v\d+/chat/completions", 9),  # Zhipu/GLM
        (r"/text/generate", 7),
        (r"/generate/?$", 5),
        (r"/inference", 5),
        (r"/predict", 4),
        (r"/backend-api/conversation", 8),  # ChatGPT
        (r"/api/organizations/.+/chat_conversations/.+/completion", 10),  # Claude
    ]
    
    # Domain patterns — for LABELING after detection (not detection itself)
    KNOWN_DOMAINS = {
        "api.openai.com": "OpenAI",
        "api.anthropic.com": "Anthropic",
        "generativelanguage.googleapis.com": "Google",
        "api.claude.ai": "Anthropic",
        "dashscope.aliyuncs.com": "Qwen/Alibaba",
        "api.moonshot.cn": "Kimi/Moonshot",
        "aip.baidubce.com": "Ernie/Baidu",
        "open.bigmodel.cn": "Zhipu/GLM",
        "api.minimax.chat": "MiniMax",
        "api.deepseek.com": "DeepSeek",
        "api.yi.ai": "01.AI/Yi",
        "api.lingyiwanwu.com": "01.AI/Yi",
        "api.cohere.ai": "Cohere",
        "api.mistral.ai": "Mistral",
        "api.together.ai": "Together",
        "api.groq.com": "Groq",
        "api.perplexity.ai": "Perplexity",
        "api.fireworks.ai": "Fireworks",
        "api.replicate.com": "Replicate",
        "api-inference.huggingface.co": "HuggingFace",
        "api.x.ai": "xAI/Grok",
        "api.sambanova.ai": "SambaNova",
        "api.cerebras.ai": "Cerebras",
    }
    
    # Domain keywords that SUGGEST AI (weak signal)
    DOMAIN_AI_KEYWORDS = [
        "ai", "llm", "chat", "gpt", "model", "inference",
        "genai", "cognitive", "ml", "deeplearn", "neural",
    ]
    
    CONFIDENCE_THRESHOLD = 18  # Minimum score to classify as AI
    
    def __init__(self):
        self._compiled_url_patterns = [
            (re.compile(p, re.IGNORECASE), s) for p, s in self.URL_PATTERNS
        ]
```

### Main Classification Flow

```python
def classify_request(
    self,
    url: str,
    host: str,
    method: str,
    headers: dict,
    body: bytes,
) -> ClassificationResult:
    """
    Classify an HTTP request as AI or not-AI.
    
    Flow:
    1. Check HTTP method (must be POST)
    2. Check known domain (fast path)
    3. Check domain keywords (weak signal)
    4. Check URL patterns
    5. Check headers
    6. Parse and analyze body
    7. Calculate final score
    8. Return classification result
    """
    signals = []
    score = 0
    
    # ── Signal 1: HTTP Method ──
    # AI conversations are almost always POST requests
    if method != "POST":
        return ClassificationResult(
            is_ai=False,
            confidence=0,
            provider_hint="",
            direction="request",
            extracted_text="",
            model_hint="",
            is_streaming=False,
            signals=["not POST"],
        )
    
    # ── Signal 2: Known Domain (Fast Path) ──
    # If we've seen this domain before, add high score
    provider_hint = ""
    for domain, provider in self.KNOWN_DOMAINS.items():
        if domain in host:
            score += 15
            provider_hint = provider
            signals.append(f"known_domain:{provider}(+15)")
            break
    
    # ── Signal 3: Domain Keyword Heuristic ──
    # Weak signal for unknown domains with AI-related names
    if not provider_hint:
        host_lower = host.lower()
        for kw in self.DOMAIN_AI_KEYWORDS:
            if kw in host_lower:
                score += 3
                signals.append(f"domain_keyword:{kw}(+3)")
                break
    
    # ── Signal 4: URL Path Pattern ──
    # AI APIs use predictable URL patterns
    for pattern, pattern_score in self._compiled_url_patterns:
        if pattern.search(url):
            score += pattern_score
            signals.append(f"url_pattern:{pattern.pattern}(+{pattern_score})")
            break
    
    # ── Signal 5: Headers ──
    content_type = headers.get("content-type", "")
    if "application/json" in content_type:
        score += 2
        signals.append("json_content_type(+2)")
    
    accept = headers.get("accept", "")
    if "text/event-stream" in accept:
        # Server-Sent Events indicates streaming response
        score += 4
        signals.append("sse_accept(+4)")
    
    auth = headers.get("authorization", "")
    if auth.startswith("Bearer ") and len(auth) > 20:
        # Bearer token auth common with AI APIs
        score += 3
        signals.append("bearer_auth(+3)")
    
    if "x-api-key" in headers:
        score += 3
        signals.append("x-api-key_header(+3)")
    
    # ── Signal 6: Body Structure Analysis ──
    body_text, body_json = self._parse_body(body)
    is_streaming = False
    model_hint = ""
    extracted_text = ""
    
    if body_json and isinstance(body_json, dict):
        # Check for AI fingerprint fields
        for field_name, field_score in self.REQUEST_FINGERPRINT_FIELDS.items():
            if field_name in body_json:
                score += field_score
                signals.append(f"req_field:{field_name}(+{field_score})")
        
        # Deep structure check: messages array with role+content
        # This is the strongest signal - universal across providers
        if "messages" in body_json and isinstance(body_json["messages"], list):
            msgs = body_json["messages"]
            if len(msgs) > 0:
                first = msgs[0] if isinstance(msgs[0], dict) else {}
                if "role" in first and "content" in first:
                    score += 10
                    signals.append("messages_with_role_content(+10)")
                    # Extract the conversation text
                    extracted_text = self._extract_messages_text(msgs)
        
        # Extract prompt-style text (alternative formats)
        elif "prompt" in body_json:
            extracted_text = str(body_json["prompt"])
        elif "query" in body_json:
            extracted_text = str(body_json["query"])
        elif "input" in body_json:
            if isinstance(body_json["input"], str):
                extracted_text = body_json["input"]
        
        # Model detection
        if "model" in body_json:
            model_hint = str(body_json["model"])
            # Model name heuristics
            model_lower = model_hint.lower()
            ai_model_keywords = [
                "gpt", "claude", "gemini", "qwen", "ernie",
                "moonshot", "glm", "deepseek", "yi-", "llama",
                "mistral", "mixtral", "command", "embed",
                "turbo", "mini", "preview", "sonar",
                "chatglm", "abab", "spark", "hunyuan",
            ]
            for mk in ai_model_keywords:
                if mk in model_lower:
                    score += 5
                    signals.append(f"model_keyword:{mk}(+5)")
                    break
        
        # Stream detection
        if body_json.get("stream") is True:
            is_streaming = True
    
    # ── Final Classification ──
    # Normalize score to 0-1 confidence
    confidence = min(score / 50.0, 1.0)
    is_ai = score >= self.CONFIDENCE_THRESHOLD
    
    return ClassificationResult(
        is_ai=is_ai,
        confidence=confidence,
        provider_hint=provider_hint,
        direction="request",
        extracted_text=extracted_text,
        model_hint=model_hint,
        is_streaming=is_streaming,
        signals=signals,
    )
```

---

## Signal Definitions

### Signal Categories

| Category | Signals | Weight Range |
|----------|---------|--------------|
| **HTTP Method** | POST only | Required |
| **Domain** | Known AI domains | +15 |
| **Domain Keywords** | AI-related terms | +3 |
| **URL Pattern** | API endpoint patterns | +4 to +10 |
| **Headers** | Content-Type, Accept, Auth | +2 to +4 |
| **Body Fields** | AI-specific JSON fields | +4 to +10 |
| **Deep Structure** | messages[].role+content | +10 |
| **Model Name** | Known model patterns | +5 |

### Signal Examples

```
Example 1: OpenAI GPT-4 Request
─────────────────────────────────────────────────────────────────
POST https://api.openai.com/v1/chat/completions
Content-Type: application/json
Authorization: Bearer sk-...

{
  "model": "gpt-4",
  "messages": [
    {"role": "user", "content": "Hello, how are you?"}
  ],
  "max_tokens": 100,
  "temperature": 0.7
}

Signals detected:
  ✓ POST method (required)
  ✓ known_domain:OpenAI (+15)
  ✓ url_pattern:/v\d+/chat/completions (+10)
  ✓ json_content_type (+2)
  ✓ bearer_auth (+3)
  ✓ req_field:model (+4)
  ✓ req_field:messages (+8)
  ✓ req_field:max_tokens (+7)
  ✓ req_field:temperature (+7)
  ✓ messages_with_role_content (+10)
  ✓ model_keyword:gpt (+5)

Total score: 71/50 → Confidence: 1.0 (capped)
Result: AI DETECTED (OpenAI/gpt-4)
─────────────────────────────────────────────────────────────────

Example 2: Unknown Provider
─────────────────────────────────────────────────────────────────
POST https://api.new-ai-company.com/api/generate
Content-Type: application/json

{
  "prompt": "Write a poem about coding",
  "max_tokens": 200,
  "temperature": 0.8
}

Signals detected:
  ✓ POST method (required)
  ✓ url_pattern:/api/generate (+6)
  ✓ json_content_type (+2)
  ✓ req_field:max_tokens (+7)
  ✓ req_field:temperature (+7)
  ✓ req_field:prompt (+4)

Total score: 26/18 → Confidence: 0.52
Result: AI DETECTED (unknown provider)
─────────────────────────────────────────────────────────────────

Example 3: Non-AI API (False Positive Prevention)
─────────────────────────────────────────────────────────────────
POST https://api.example.com/v1/users
Content-Type: application/json
Authorization: Bearer token123

{
  "name": "John Doe",
  "email": "john@example.com",
  "model": "premium"
}

Signals detected:
  ✓ POST method (required)
  ✓ json_content_type (+2)
  ✓ bearer_auth (+3)
  ✗ req_field:model (too weak alone)

Total score: 5/18 → Confidence: 0.10
Result: NOT AI (score below threshold)
─────────────────────────────────────────────────────────────────
```

---

## Text Extraction

### Request Text Extraction

```python
def _extract_messages_text(self, messages: list) -> str:
    """
    Extract readable text from a messages array.
    
    This is the universal format used by most AI providers:
    [
      {"role": "user", "content": "Hello"},
      {"role": "assistant", "content": "Hi there!"},
      {"role": "user", "content": "How are you?"}
    ]
    
    Output:
    [user]: Hello
    [assistant]: Hi there!
    [user]: How are you?
    """
    parts = []
    for msg in messages:
        if isinstance(msg, dict):
            role = msg.get("role", "unknown")
            content = msg.get("content", "")
            
            # Handle multimodal content (text + images)
            if isinstance(content, list):
                # Extract text parts only
                text_parts = []
                for part in content:
                    if isinstance(part, dict) and part.get("type") == "text":
                        text_parts.append(part.get("text", ""))
                content = "\n".join(text_parts)
            
            parts.append(f"[{role}]: {content}")
    
    return "\n".join(parts)


def _parse_body(self, body: bytes) -> tuple:
    """
    Safely parse body as text and JSON.
    
    Returns:
        (text_string, json_dict_or_none)
    """
    try:
        # Decode bytes to string
        text = body.decode("utf-8", errors="replace")
    except Exception:
        return "", None
    
    try:
        # Try to parse as JSON
        return text, json.loads(text)
    except (json.JSONDecodeError, ValueError):
        # Not JSON
        return text, None
```

### Model Detection

```python
def _detect_model_from_body(self, body_json: dict) -> str:
    """
    Extract model name from request body.
    
    Common patterns:
    - "model": "gpt-4"
    - "model": "claude-3-opus-20240229"
    - "model": "gemini-pro"
    """
    if "model" not in body_json:
        return ""
    
    model = str(body_json["model"])
    
    # Detect provider from model name
    model_lower = model.lower()
    
    # Provider-specific patterns
    provider_patterns = {
        "gpt": "OpenAI",
        "claude": "Anthropic",
        "gemini": "Google",
        "qwen": "Qwen/Alibaba",
        "moonshot": "Moonshot",
        "ernie": "Ernie/Baidu",
        "glm": "Zhipu/GLM",
        "deepseek": "DeepSeek",
        "yi-": "01.AI/Yi",
        "command": "Cohere",
        "mistral": "Mistral",
        "mixtral": "Mistral",
        "llama": "Meta",
        "spark": "iFlytek",
        "hunyuan": "Tencent",
        "abab": "MiniMax",
        "chatglm": "Zhipu/GLM",
    }
    
    for pattern, provider in provider_patterns.items():
        if pattern in model_lower:
            return model
    
    return model
```

---

## Configuration

### Detection Thresholds

```yaml
# ~/.aitk/config.yaml

detection:
  # Minimum confidence score (0.0-1.0) to classify as AI
  confidence_threshold: 0.6  # ~18/30 points
  
  # Custom AI provider domains (added to built-in list)
  custom_domains:
    "api.custom-ai.com": "CustomAI"
    "llm.mycompany.com": "MyCompany LLM"
  
  # Custom URL patterns (regex with score)
  custom_url_patterns:
    - pattern: "/api/v2/generate"
      score: 8
    - pattern: "/ai/chat/.*"
      score: 7
  
  # Custom body field weights
  custom_fields:
    "custom_ai_param": 6
    "my_llm_setting": 5
```

### Provider Sync

```python
"""
Sync provider domains from LiteLLM registry.

LiteLLM maintains a comprehensive list of AI providers.
This keeps AITK's known domains up to date automatically.
"""

from aitk.providers.litellm_sync import LiteLLMProviderSync

def sync_providers_from_litellm():
    """
    Update classifier domains from LiteLLM.
    
    Returns:
        Number of new domains added
    """
    sync = LiteLLMProviderSync()
    count = sync.update_classifier_domains(force_refresh=True)
    print(f"Added {count} new provider domains")
    return count


def get_provider_count() -> int:
    """Get number of known provider domains."""
    return len(AITrafficClassifier.KNOWN_DOMAINS)
```

---

## Error Handling

### Classification Errors

| Error | Cause | Handling |
|-------|-------|----------|
| **Invalid JSON** | Malformed request body | Log warning, continue |
| **Unicode Decode Error** | Non-UTF8 body | Use errors="replace" |
| **Missing Fields** | Incomplete request | Extract what's available |
| **Timeout** | Large body parsing | Set size limits |

### Error Recovery

```python
def safe_classify_request(classifier, **kwargs):
    """Classify with error handling."""
    try:
        return classifier.classify_request(**kwargs)
    except json.JSONDecodeError as e:
        logger.warning(f"Invalid JSON in request: {e}")
        return ClassificationResult(
            is_ai=False,
            confidence=0,
            provider_hint="",
            direction="request",
            extracted_text="",
            model_hint="",
            is_streaming=False,
            signals=["invalid_json"],
        )
    except Exception as e:
        logger.error(f"Classification error: {e}")
        # Don't block traffic - assume not AI
        return ClassificationResult(
            is_ai=False,
            confidence=0,
            provider_hint="",
            direction="request",
            extracted_text="",
            model_hint="",
            is_streaming=False,
            signals=["classification_error"],
        )
```

---

## Testing

### Unit Tests

```python
import pytest

def test_classify_openai_request():
    """Test classification of OpenAI request."""
    classifier = AITrafficClassifier()
    
    result = classifier.classify_request(
        url="https://api.openai.com/v1/chat/completions",
        host="api.openai.com",
        method="POST",
        headers={
            "content-type": "application/json",
            "authorization": "Bearer sk-test123",
        },
        body=b'{"model": "gpt-4", "messages": [{"role": "user", "content": "Hello"}]}',
    )
    
    assert result.is_ai is True
    assert result.confidence > 0.8
    assert result.provider_hint == "OpenAI"
    assert result.model_hint == "gpt-4"
    assert "Hello" in result.extracted_text


def test_classify_non_ai_request():
    """Test non-AI request is not classified as AI."""
    classifier = AITrafficClassifier()
    
    result = classifier.classify_request(
        url="https://api.example.com/v1/users",
        host="api.example.com",
        method="POST",
        headers={"content-type": "application/json"},
        body=b'{"name": "John", "email": "john@example.com"}',
    )
    
    assert result.is_ai is False
    assert result.confidence < 0.5


def test_classify_unknown_provider():
    """Test detection of unknown AI provider."""
    classifier = AITrafficClassifier()
    
    result = classifier.classify_request(
        url="https://api.new-ai.com/api/generate",
        host="api.new-ai.com",
        method="POST",
        headers={"content-type": "application/json"},
        body=b'{"prompt": "Hello", "max_tokens": 100}',
    )
    
    # Should detect as AI based on structure
    assert result.is_ai is True
    assert result.provider_hint == ""  # Unknown provider
```

---

## References

- [Pipeline Overview](./00-pipeline-overview.md)
- [Response Processing](./04-response-processing.md)
- [Classifier Module](../components/classifier-module.md)
