# Identification and Tagging System

**Version:** 2.0.0  
**Last Updated:** March 2026  
**Status:** Production

---

## Overview

The identification and tagging system provides universal detection and labeling of AI conversations across all providers. Unlike traditional approaches that maintain provider-specific adapters, AITK uses **structural analysis** to identify AI traffic and automatically tag conversations with metadata.

### Purpose

- **Identify** AI conversations by structural patterns
- **Tag** conversations with provider, model, and metadata
- **Track** discovered domains and providers
- **Enable** search and categorization

### Key Characteristics

| Characteristic | Description |
|----------------|-------------|
| **Provider-Agnostic** | Detects by structure, not domain lists |
| **Auto-Discovery** | Learns new providers automatically |
| **Rich Metadata** | Captures confidence, signals, timestamps |
| **Deduplication** | Prevents duplicate storage |

---

## Identification Architecture

### Identification Layers

```
┌─────────────────────────────────────────────────────────────────────┐
│                    IDENTIFICATION LAYERS                            │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  LAYER 1: Domain Identification                               │ │
│  │  ─────────────────────────────                                │ │
│  │  • Known domain matching                                      │ │
│  │  • Domain keyword heuristics                                  │ │
│  │  • Provider label assignment                                  │ │
│  │                                                                │ │
│  │  Confidence: High (if known domain)                           │ │
│  │  Fallback: Continue to Layer 2                                │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                              │                                      │
│                              ▼                                      │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  LAYER 2: URL Pattern Identification                          │ │
│  │  ─────────────────────────────────                            │ │
│  │  • API endpoint pattern matching                              │ │
│  │  • Path-based inference                                       │ │
│  │  • Version detection (v1, v2, etc.)                           │ │
│  │                                                                │ │
│  │  Confidence: Medium-High                                      │ │
│  │  Fallback: Continue to Layer 3                                │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                              │                                      │
│                              ▼                                      │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  LAYER 3: Body Structure Identification                       │ │
│  │  ────────────────────────────────────                         │ │
│  │  • JSON field analysis                                        │ │
│  │  • AI fingerprint detection                                   │ │
│  │  • Deep structure validation                                  │ │
│  │                                                                │ │
│  │  Confidence: High (most reliable)                             │ │
│  │  Fallback: Continue to Layer 4                                │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                              │                                      │
│                              ▼                                      │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  LAYER 4: Model Name Identification                           │ │
│  │  ─────────────────────────────                                │ │
│  │  • Model string parsing                                       │ │
│  │  • Provider inference from model name                         │ │
│  │  • Model family classification                                │ │
│  │                                                                │ │
│  │  Confidence: Medium                                           │ │
│  │  Fallback: Mark as "unknown"                                  │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Identification Flow

```
┌──────────────────────────────────────────────────────────────────────┐
│                      IDENTIFICATION FLOW                             │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  HTTP Request Intercepted                                          │
│         │                                                            │
│         ▼                                                            │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  Step 1: Check Known Domains                                │   │
│  │  ─────────────────────────────────                          │   │
│  │  host = "api.openai.com"                                    │   │
│  │  Match: KNOWN_DOMAINS["api.openai.com"] = "OpenAI"          │   │
│  │  Result: provider_hint = "OpenAI" (+15 points)              │   │
│  └─────────────────────────────────────────────────────────────┘   │
│         │                                                            │
│         ▼                                                            │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  Step 2: Check URL Patterns                                 │   │
│  │  ───────────────────────                                    │   │
│  │  path = "/v1/chat/completions"                              │   │
│  │  Match: /v\\d+/chat/completions → +10 points                │   │
│  │  Result: Strong AI endpoint signal                          │   │
│  └─────────────────────────────────────────────────────────────┘   │
│         │                                                            │
│         ▼                                                            │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  Step 3: Parse Request Body                                 │   │
│  │  ────────────────────────                                   │   │
│  │  body = {"model": "gpt-4", "messages": [...]}               │   │
│  │  Fields detected:                                           │   │
│  │    • model (+4)                                             │   │
│  │    • messages (+8)                                          │   │
│  │    • messages[].role + content (+10)                        │   │
│  │  Result: Multiple AI fingerprints                           │   │
│  └─────────────────────────────────────────────────────────────┘   │
│         │                                                            │
│         ▼                                                            │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  Step 4: Extract Model Name                                 │   │
│  │  ────────────────────────                                   │   │
│  │  model = "gpt-4"                                            │   │
│  │  Pattern match: "gpt" → OpenAI family                       │   │
│  │  Result: model_hint = "gpt-4" (+5 points)                   │   │
│  └─────────────────────────────────────────────────────────────┘   │
│         │                                                            │
│         ▼                                                            │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  Step 5: Calculate Final Score                              │   │
│  │  ─────────────────────────────                              │   │
│  │  Total: 15 + 10 + 4 + 8 + 10 + 5 = 52 points                │   │
│  │  Confidence: min(52/50, 1.0) = 1.0                          │   │
│  │  Threshold: 18 points                                       │   │
│  │  Result: AI DETECTED (confidence: 100%)                     │   │
│  └─────────────────────────────────────────────────────────────┘   │
│         │                                                            │
│         ▼                                                            │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  Step 6: Generate Tags                                      │   │
│  │  ─────────────────────                                      │   │
│  │  Tags:                                                      │   │
│  │    • provider:openai                                        │   │
│  │    • model:gpt-4                                            │   │
│  │    • endpoint:chat_completions                              │   │
│  │    • confidence:high                                        │   │
│  │    • captured:2026-03-27                                    │   │
│  └─────────────────────────────────────────────────────────────┘   │
│         │                                                            │
│         ▼                                                            │
│  Store to Vault with metadata                                      │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

---

## Provider Detection

### Known Domain Matching

**Primary identification method:**

```python
# Known AI provider domains
KNOWN_DOMAINS = {
    # Western Providers
    "api.openai.com": "OpenAI",
    "api.anthropic.com": "Anthropic",
    "api.claude.ai": "Anthropic",
    "generativelanguage.googleapis.com": "Google",
    
    # Chinese Providers
    "dashscope.aliyuncs.com": "Qwen/Alibaba",
    "api.moonshot.cn": "Kimi/Moonshot",
    "aip.baidubce.com": "Ernie/Baidu",
    "open.bigmodel.cn": "Zhipu/GLM",
    "api.minimax.chat": "MiniMax",
    "api.deepseek.com": "DeepSeek",
    "api.yi.ai": "01.AI/Yi",
    "api.lingyiwanwu.com": "01.AI/Yi",
    
    # Other Providers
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

def check_known_domain(self, host: str) -> tuple:
    """
    Check if host matches a known AI provider domain.
    
    Args:
        host: Request hostname
    
    Returns:
        (provider_name, score) or ("", 0)
    """
    for domain, provider in self.KNOWN_DOMAINS.items():
        if domain in host:
            return provider, 15  # High confidence
    
    return "", 0
```

### Domain Keyword Heuristics

**For unknown domains with AI-related names:**

```python
DOMAIN_AI_KEYWORDS = [
    "ai",        # Generic AI
    "llm",       # Large Language Model
    "chat",      # Chat service
    "gpt",       # GPT-style models
    "model",     # Model serving
    "inference", # Inference API
    "genai",     # Generative AI
    "cognitive", # Cognitive services
    "ml",        # Machine Learning
    "deeplearn", # Deep Learning
    "neural",    # Neural networks
]

def check_domain_keywords(self, host: str) -> tuple:
    """
    Check for AI-related keywords in domain name.
    
    Weak signal - used when domain not in known list.
    """
    host_lower = host.lower()
    
    for keyword in self.DOMAIN_AI_KEYWORDS:
        if keyword in host_lower:
            return True, 3  # Low confidence
    
    return False, 0
```

### Model Name Detection

**Extract and classify model names:**

```python
AI_MODEL_PATTERNS = {
    # OpenAI
    "gpt": "OpenAI",
    "gpt-4": "OpenAI GPT-4",
    "gpt-3.5": "OpenAI GPT-3.5",
    "o1-": "OpenAI O1",
    
    # Anthropic
    "claude": "Anthropic Claude",
    "claude-3": "Anthropic Claude 3",
    
    # Google
    "gemini": "Google Gemini",
    "palm": "Google PaLM",
    
    # Chinese Providers
    "qwen": "Qwen/Alibaba",
    "ernie": "Ernie/Baidu",
    "moonshot": "Moonshot/Kimi",
    "glm": "Zhipu/GLM",
    "deepseek": "DeepSeek",
    "yi-": "01.AI/Yi",
    "abab": "MiniMax",
    "spark": "iFlytek Spark",
    "hunyuan": "Tencent Hunyuan",
    "chatglm": "Zhipu ChatGLM",
    
    # Other Providers
    "llama": "Meta Llama",
    "mistral": "Mistral AI",
    "mixtral": "Mistral Mixtral",
    "command": "Cohere Command",
    "sonar": "Perplexity Sonar",
}

def detect_model_provider(self, model_name: str) -> str:
    """
    Infer provider from model name.
    
    Args:
        model_name: Model string (e.g., "gpt-4-turbo")
    
    Returns:
        Provider name or "Unknown"
    """
    model_lower = model_name.lower()
    
    for pattern, provider in AI_MODEL_PATTERNS.items():
        if pattern in model_lower:
            return provider
    
    return "Unknown"
```

---

## Tagging System

### Tag Categories

| Category | Tags | Example |
|----------|------|---------|
| **Provider** | `provider:{name}` | `provider:openai` |
| **Model** | `model:{name}` | `model:gpt-4` |
| **Endpoint** | `endpoint:{type}` | `endpoint:chat_completions` |
| **Confidence** | `confidence:{level}` | `confidence:high` |
| **Streaming** | `streaming:{bool}` | `streaming:true` |
| **Temporal** | `captured:{date}` | `captured:2026-03-27` |
| **Custom** | User-defined | `project:myapp` |

### Automatic Tag Generation

```python
def generate_tags(self, result: ClassificationResult) -> list:
    """
    Generate tags from classification result.
    
    Tags stored in database for search and filtering.
    """
    tags = []
    
    # Provider tag
    if result.provider_hint:
        provider_slug = result.provider_hint.lower().replace("/", "-")
        tags.append(f"provider:{provider_slug}")
    
    # Model tag
    if result.model_hint:
        model_slug = result.model_hint.lower().replace("/", "-")
        tags.append(f"model:{model_slug}")
    
    # Confidence tag
    if result.confidence >= 0.9:
        tags.append("confidence:very-high")
    elif result.confidence >= 0.7:
        tags.append("confidence:high")
    elif result.confidence >= 0.5:
        tags.append("confidence:medium")
    else:
        tags.append("confidence:low")
    
    # Streaming tag
    if result.is_streaming:
        tags.append("streaming:true")
    
    # Endpoint tag (from URL)
    endpoint_tag = self._extract_endpoint_tag(result)
    if endpoint_tag:
        tags.append(endpoint_tag)
    
    # Capture date
    from datetime import datetime
    today = datetime.now().strftime("%Y-%m-%d")
    tags.append(f"captured:{today}")
    
    return tags


def _extract_endpoint_tag(self, result) -> str:
    """Extract endpoint type from URL pattern."""
    # Implementation depends on URL patterns matched
    # Examples:
    # /v1/chat/completions → endpoint:chat_completions
    # /api/generate → endpoint:generate
    # /v1/messages → endpoint:messages
    pass
```

### User-Defined Tags

```python
class Vault:
    def add_tags(self, conv_id: str, tags: list) -> bool:
        """
        Add user-defined tags to a conversation.
        
        Args:
            conv_id: Conversation ID
            tags: List of tags to add
        
        Tags are stored as JSON array in database.
        """
        # Get existing tags
        conv = self.get_conversation(conv_id)
        if not conv:
            return False
        
        existing_tags = json.loads(conv.get("tags", "[]"))
        
        # Add new tags (avoid duplicates)
        for tag in tags:
            if tag not in existing_tags:
                existing_tags.append(tag)
        
        # Update database
        self.conn.execute("""
            UPDATE conversations 
            SET tags = ? 
            WHERE id = ?
        """, (json.dumps(existing_tags), conv_id))
        
        self.conn.commit()
        return True
    
    def remove_tags(self, conv_id: str, tags: list) -> bool:
        """Remove tags from a conversation."""
        conv = self.get_conversation(conv_id)
        if not conv:
            return False
        
        existing_tags = json.loads(conv.get("tags", "[]"))
        
        # Remove specified tags
        existing_tags = [t for t in existing_tags if t not in tags]
        
        self.conn.execute("""
            UPDATE conversations 
            SET tags = ? 
            WHERE id = ?
        """, (json.dumps(existing_tags), conv_id))
        
        self.conn.commit()
        return True
    
    def search_by_tag(self, tag: str, limit: int = 50) -> list:
        """
        Search conversations by tag.
        
        Args:
            tag: Tag to search for
            limit: Maximum results
        
        Returns:
            List of matching conversations
        """
        # Search in tags JSON array
        rows = self.conn.execute("""
            SELECT * FROM conversations
            WHERE tags LIKE ?
            ORDER BY timestamp DESC
            LIMIT ?
        """, (f"%{tag}%", limit)).fetchall()
        
        return [dict(r) for r in rows]
```

---

## Domain Discovery

### Auto-Discovery System

```python
"""
Domain discovery tracks ALL domains that interact with AITK,
automatically learning which ones are AI providers.

This enables detection of new/unknown providers without code changes.
"""

class DomainDiscovery:
    """
    Automatic AI domain discovery and tracking.
    
    Database table: domains
    - domain: Domain name (primary key)
    - first_seen: First detection timestamp
    - last_seen: Most recent detection
    - hit_count: Total conversations captured
    - is_ai: AI confirmation (-1=no, 0=unknown, 1=yes)
    - avg_confidence: Average classification confidence
    - provider_label: Detected provider name
    """
    
    def track_domain(
        self,
        domain: str,
        is_ai: bool,
        confidence: float,
        provider_label: str = "",
    ):
        """
        Track domain interaction.
        
        Args:
            domain: Domain name
            is_ai: Whether classified as AI
            confidence: Classification confidence
            provider_label: Provider name if known
        """
        from datetime import datetime
        now = datetime.now(timezone.utc).isoformat()
        
        if is_ai:
            # AI domain - update statistics
            self.conn.execute("""
                INSERT INTO domains (
                    domain, first_seen, last_seen, hit_count,
                    is_ai, avg_confidence, provider_label
                ) VALUES (?, ?, ?, 1, 1, ?, ?)
                ON CONFLICT(domain) DO UPDATE SET
                    last_seen = ?,
                    hit_count = hit_count + 1,
                    avg_confidence = (
                        avg_confidence * hit_count + ?
                    ) / (hit_count + 1),
                    is_ai = 1,
                    provider_label = COALESCE(
                        NULLIF(?, ''),
                        provider_label
                    )
            """, (
                domain, now, now, confidence, provider_label,
                now, confidence, provider_label,
            ))
        else:
            # Non-AI domain - track for statistics
            self.conn.execute("""
                INSERT OR IGNORE INTO domains 
                (domain, first_seen, last_seen, hit_count, is_ai)
                VALUES (?, ?, ?, 1, 0)
            """, (domain, now, now))
        
        self.conn.commit()
    
    def get_discovered_domains(self) -> list:
        """
        Get all discovered domains sorted by hit count.
        
        Returns:
            List of domain records
        """
        rows = self.conn.execute("""
            SELECT * FROM domains
            ORDER BY hit_count DESC
        """).fetchall()
        
        return [dict(r) for r in rows]
    
    def get_ai_domains(self) -> list:
        """Get only confirmed AI domains."""
        rows = self.conn.execute("""
            SELECT * FROM domains
            WHERE is_ai = 1
            ORDER BY hit_count DESC
        """).fetchall()
        
        return [dict(r) for r in rows]
    
    def get_unknown_domains(self) -> list:
        """Get domains with unknown AI status."""
        rows = self.conn.execute("""
            SELECT * FROM domains
            WHERE is_ai = 0
            ORDER BY hit_count DESC
        """).fetchall()
        
        return [dict(r) for r in rows]
```

### Domain Learning

```python
def learn_from_classification(
    self,
    host: str,
    result: ClassificationResult,
):
    """
    Learn from classification results.
    
    If a domain consistently shows AI patterns,
    add it to known domains for faster detection.
    """
    # Track in discovery system
    self.domain_discovery.track_domain(
        domain=host,
        is_ai=result.is_ai,
        confidence=result.confidence,
        provider_label=result.provider_hint,
    )
    
    # If high confidence and not in known domains,
    # consider adding to dynamic known list
    if (
        result.is_ai and
        result.confidence > 0.9 and
        host not in self.KNOWN_DOMAINS and
        result.provider_hint
    ):
        # Add to runtime known domains (not persisted)
        self._runtime_known_domains[host] = result.provider_hint
        logger.info(f"Learned new AI domain: {host} → {result.provider_hint}")
```

---

## Deduplication

### Conversation Deduplication

```python
def generate_conversation_id(
    self,
    timestamp: str,
    request_host: str,
    prompt_text: str,
) -> str:
    """
    Generate unique conversation ID with deduplication.
    
    Uses SHA256 hash of:
    - Timestamp
    - Request host
    - Prompt hash (SHA256 of prompt text)
    
    This ensures:
    - Same prompt at different times → different IDs
    - Same prompt to different providers → different IDs
    - Accidental duplicate captures → same ID (detected)
    """
    import hashlib
    
    # Hash the prompt for privacy and consistency
    prompt_hash = hashlib.sha256(
        prompt_text.encode()
    ).hexdigest()[:16]
    
    # Generate conversation ID
    conv_id = hashlib.sha256(
        f"{timestamp}:{request_host}:{prompt_hash}".encode()
    ).hexdigest()[:24]
    
    return conv_id, prompt_hash


def store_conversation(self, **kwargs) -> str:
    """
    Store conversation with deduplication check.
    
    Before inserting, check if similar conversation exists
    based on prompt_hash and timestamp proximity.
    """
    now = datetime.now(timezone.utc).isoformat()
    conv_id, prompt_hash = self.generate_conversation_id(
        timestamp=now,
        request_host=kwargs["request_host"],
        prompt_text=kwargs["prompt_text"],
    )
    
    # Check for recent duplicates (within 1 second)
    recent = self.conn.execute("""
        SELECT id FROM conversations
        WHERE prompt_hash = ?
          AND request_host = ?
          AND timestamp > datetime(?, '-1 second')
        LIMIT 1
    """, (prompt_hash, kwargs["request_host"], now)).fetchone()
    
    if recent:
        # Duplicate detected - skip storage
        logger.debug(f"Duplicate conversation skipped: {conv_id}")
        return recent["id"]
    
    # Store new conversation
    # ... (insert logic)
    
    return conv_id
```

---

## Metadata Management

### Captured Metadata

```python
"""
Each conversation stores comprehensive metadata:

{
  "id": "abc123def456",           # Unique identifier
  "timestamp": "2026-03-27T10:30:00Z",
  "provider": "OpenAI",
  "model": "gpt-4o",
  
  # Request metadata
  "request_host": "api.openai.com",
  "request_url": "/v1/chat/completions",
  "request_method": "POST",
  
  # Extracted text
  "prompt_text": "[user]: Hello...",
  "response_text": "[assistant]: Hi...",
  
  # Classification metadata
  "confidence": 0.98,
  "signals": [
    "known_domain:OpenAI(+15)",
    "url_pattern:/v1/chat/completions(+10)",
    "messages_with_role_content(+10)"
  ],
  "is_streaming": false,
  
  # Computed fields
  "prompt_hash": "a1b2c3d4e5f6",
  "prompt_chars": 150,
  "response_chars": 450,
  
  # User annotations
  "tags": ["provider:openai", "model:gpt-4o"],
  "notes": "",
  "flagged": 0
}
```

### Signal Tracking

```python
"""
Signals provide audit trail of classification decision.

Each signal records:
- What pattern matched
- How many points it contributed
- Category of signal

Example signals:
- "known_domain:OpenAI(+15)"
- "url_pattern:/v1/chat/completions(+10)"
- "req_field:messages(+8)"
- "messages_with_role_content(+10)"
- "model_keyword:gpt(+5)"
"""

def log_signals(self, signals: list):
    """
    Log classification signals for debugging.
    
    Signals stored as JSON array in database.
    Useful for:
    - Debugging false positives/negatives
    - Understanding classification decisions
    - Tuning detection thresholds
    """
    logger.debug(f"Classification signals: {signals}")
    
    # Store in database
    # signals column is TEXT (JSON array)
```

---

## API Reference

### Classification API

```python
from aitk import AITrafficClassifier

# Initialize classifier
classifier = AITrafficClassifier()

# Classify request
result = classifier.classify_request(
    url="https://api.openai.com/v1/chat/completions",
    host="api.openai.com",
    method="POST",
    headers={"content-type": "application/json"},
    body=b'{"messages": [{"role": "user", "content": "Hello"}]}',
)

# Access results
print(f"Is AI: {result.is_ai}")
print(f"Confidence: {result.confidence:.0%}")
print(f"Provider: {result.provider_hint}")
print(f"Model: {result.model_hint}")
print(f"Extracted text: {result.extracted_text[:100]}")
print(f"Signals: {result.signals}")
```

### Tag Management API

```python
from aitk import Vault

# Initialize vault
vault = Vault()

# Add tags to conversation
vault.add_tags("conv_id_123", ["important", "project:x"])

# Remove tags
vault.remove_tags("conv_id_123", ["important"])

# Search by tag
results = vault.search_by_tag("provider:openai")

# Get all tags for conversation
conv = vault.get_conversation("conv_id_123")
tags = json.loads(conv["tags"])
```

### Domain Discovery API

```python
from aitk import Vault

vault = Vault()

# Get all discovered domains
domains = vault.get_discovered_domains()
for domain in domains:
    print(f"{domain['domain']}: {domain['hit_count']} hits, AI={domain['is_ai']}")

# Get only AI domains
ai_domains = vault.get_ai_domains()

# Get unknown domains (for investigation)
unknown = vault.get_unknown_domains()
```

---

## References

- [Architecture Overview](../architecture/01-architecture-overview.md)
- [Request Classification](./03-request-classification.md)
- [Storage System](../core-systems/02-storage-system.md)
- [Classifier Module](../components/classifier-module.md)
