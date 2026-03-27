# Solution Design

**Version:** 2.0.0  
**Last Updated:** March 2026  
**Status:** Production

---

## Table of Contents

1. [Introduction](#introduction)
2. [Problem Statement](#problem-statement)
3. [Design Goals](#design-goals)
4. [System Context](#system-context)
5. [Component Design](#component-design)
6. [Data Design](#data-design)
7. [Interface Design](#interface-design)
8. [Error Handling](#error-handling)
9. [Testing Strategy](#testing-strategy)

---

## Introduction

This document describes the detailed solution design for the **Universal AI Text Data Sovereignty Toolkit (AITK)**. It translates the high-level architecture into implementable components, interfaces, and data structures.

### Purpose

This solution design serves as:
- **Implementation guide** for developers
- **Integration reference** for third-party systems
- **Maintenance documentation** for operations teams
- **Compliance artifact** for security audits

### Scope

This document covers:
- Component-level design specifications
- Data structures and schemas
- API contracts and interfaces
- Error handling strategies
- Testing approaches

**Out of scope:**
- Business requirements (see PRD)
- High-level architecture (see Architecture Overview)
- Deployment procedures (see Deployment Guide)

---

## Problem Statement

### Current State

Users interacting with AI services face critical challenges:

1. **Data Fragmentation**: Conversations scattered across multiple providers with no unified view
2. **Vendor Lock-in**: Each provider stores data in proprietary formats, inaccessible to users
3. **No Portability**: Users cannot export or migrate their AI conversation history
4. **Privacy Concerns**: All conversation data stored on provider servers without user control
5. **Future Risk**: If a provider shuts down, all conversation history is lost

### Desired State

Users should have:
- **Complete ownership** of all AI conversations
- **Unified view** across all providers (Western, Asian, future)
- **Full-text search** across entire conversation history
- **Export capability** in standard formats
- **Local storage** with optional cloud sync

---

## Design Goals

### Primary Goals

| Goal | Description | Success Metric |
|------|-------------|----------------|
| **Universal Coverage** | Capture ALL AI traffic regardless of provider | Works with any HTTPS+JSON AI API |
| **Zero Configuration** | Auto-detect providers without manual setup | No provider-specific config needed |
| **Data Sovereignty** | All data stored locally first | 100% of captures in local vault |
| **Transparent Operation** | No impact on user experience | < 100ms latency overhead |
| **Future-Proof** | Automatically detect new providers | No code changes for new providers |

### Secondary Goals

| Goal | Description | Success Metric |
|------|-------------|----------------|
| **Searchability** | Full-text search across all conversations | < 500ms query response |
| **Exportability** | Export in standard formats | JSON, JSONL support |
| **Extensibility** | Easy to add custom detection rules | Plugin-friendly architecture |
| **Observability** | Comprehensive diagnostics | Health checks for all components |

### Constraints

| Constraint | Rationale |
|------------|-----------|
| Python 3.10+ | Required for modern async features |
| Local-first storage | Data sovereignty requirement |
| MITMProxy-based | Mature, battle-tested TLS interception |
| SQLite | Zero-configuration, embedded database |
| Windows-first | Primary deployment platform |

---

## System Context

### Context Diagram

```

                         EXTERNAL ENTITIES                           

                                                                     
                      
     User                  AI Provider             VIVIM      
    (Browser/              (OpenAI,               Platform    
     App)                  Anthropic)             (Optional)  
                      
                                                                  
          1. HTTPS Request                                        
         [Start]                                 
                                                                  
          2. Intercepted by AITK                                  
                                          
                                                                  
          3. Classification                                       
                                                                  
          4. Local Storage                                        
                                                                  
          5. Re-encrypted                                         
         [Start]                                 
                                                                  
                                  6. Response                     
                                          
                                                                  
          7. Classification                                       
                                                                  
          8. Local Storage                                        
                                                                  
                                                                  
                                  9. Optional Sync                
         [Start]         
                                                                     

```

### Component Context

```

                         AITK SYSTEM                                 

                                                                     
    
    CAPTURE LAYER                                                  
                                                      
                 
       Network           TLS           Certificate          
       Funnel     [Start]   Proxy      [Start]   Manager              
      (iptables/      (mitmproxy)     (CA install)          
       pf)                                                  
                 
    
                                                                    
                                                                    
    
    CLASSIFICATION LAYER                                           
                                               
                                  
       AI               WebUI                                 
      Traffic         Classifier                              
      Classifier      (optional)                              
                                  
    
                                                                    
                                                                    
    
    STORAGE LAYER                                                  
                                                      
                 
        Vault          Full-Text        Export             
      (SQLite)    [Start]   Search     [Start]   (JSON/L)            
                       (FTS5)                              
                 
    
                                                                    
                                                                    
    
    INTERFACE LAYER                                                
                                                    
                 
         CLI          Diagnostics      Optional            
      (Typer)          Engine         VIVIM Sync           
                 
    
                                                                     

```

---

## Component Design

### 1. Network Funnel Component

#### 1.1 Responsibility

Force all HTTPS traffic through the local proxy, preventing bypass via direct connections.

#### 1.2 Design

**Windows Implementation:**

```python
class WindowsNetworkFunnel:
    """
    Configures Windows network stack to route traffic through proxy.
    """
    
    def enable_system_proxy(self, host: str, port: int) -> bool:
        """
        Set system-wide proxy via registry.
        
        Registry path: HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings
        Values:
          - ProxyEnable (DWORD): 1 = enabled
          - ProxyServer (STRING): "host:port"
        """
    
    def disable_system_proxy(self) -> bool:
        """Restore original proxy settings."""
    
    def configure_windivert(self, ports: List[int], filter_expr: str) -> bool:
        """
        Optional: Kernel-level packet redirection using WinDivert.
        
        Filter example: "tcp.DstPort == 443"
        """
```

**Linux Implementation:**

```python
class LinuxNetworkFunnel:
    """
    Configures iptables/nftables for transparent proxying.
    """
    
    def setup_iptables_redirect(self, proxy_port: int) -> bool:
        """
        Create iptables REDIRECT rule.
        
        Command:
          iptables -t nat -A OUTPUT -p tcp --dport 443 \
            -j REDIRECT --to-ports {proxy_port}
        """
    
    def cleanup_iptables_redirect(self) -> bool:
        """Remove REDIRECT rules."""
```

#### 1.3 Interfaces

| Interface | Type | Description |
|-----------|------|-------------|
| `enable_system_proxy()` | Method | Enable proxy redirection |
| `disable_system_proxy()` | Method | Disable proxy redirection |
| `configure_windivert()` | Method | Configure kernel-level capture (Windows) |
| `setup_iptables_redirect()` | Method | Configure iptables (Linux) |

#### 1.4 Error Handling

| Error | Handling |
|-------|----------|
| No admin privileges | Request elevation via UAC/sudo |
| Port already in use | Try alternative port or report error |
| iptables locked | Report conflict, suggest manual cleanup |

---

### 2. TLS Interception Component

#### 2.1 Responsibility

Decrypt HTTPS traffic, pass to classifier, re-encrypt and forward.

#### 2.2 Design

**MITMProxy Addon:**

```python
class UniversalAICapture:
    """
    mitmproxy addon that captures and classifies AI traffic.
    
    Lifecycle:
    1. mitmproxy loads addon on startup
    2. For each HTTP flow:
       a. request() called with request data
       b. Classify request
       c. Store classification result
       d. response() called with response data
       e. Classify response
       f. Store conversation to Vault
    """
    
    def __init__(self):
        self.classifier = AITrafficClassifier()
        self.webui_classifier = WebUIClassifier()
        self.vault = Vault()
        self._pending = {}  # Flow ID → ClassificationResult
    
    def request(self, flow: http.HTTPFlow):
        """
        Called when HTTP request is intercepted.
        
        Flow:
          1. Check if POST request
          2. Classify as AI or not-AI
          3. Store classification result for response matching
          4. Log classification details
        """
        if flow.request.method != "POST":
            return
        
        result = self.classifier.classify_request(
            url=flow.request.path,
            host=flow.request.host,
            method=flow.request.method,
            headers=dict(flow.request.headers),
            body=flow.request.content or b"",
        )
        
        if result.is_ai:
            self._pending[flow.id] = result
    
    def response(self, flow: http.HTTPFlow):
        """
        Called when HTTP response is intercepted.
        
        Flow:
          1. Retrieve stored request classification
          2. Classify response
          3. Extract text (prompt + response)
          4. Store to Vault
        """
        req_result = self._pending.pop(flow.id, None)
        if req_result is None:
            return
        
        resp_result = self.classifier.classify_response(
            status_code=flow.response.status_code,
            headers=dict(flow.response.headers),
            body=flow.response.content or b"",
            request_was_ai=True,
        )
        
        # Store conversation
        self.vault.store_conversation(
            request_host=flow.request.host,
            request_url=flow.request.path,
            request_method=flow.request.method,
            request_headers=dict(flow.request.headers),
            request_body=flow.request.content or b"",
            response_status=flow.response.status_code,
            response_headers=dict(flow.response.headers),
            response_body=flow.response.content or b"",
            prompt_text=req_result.extracted_text,
            response_text=resp_result.extracted_text,
            provider=req_result.provider_hint,
            model=req_result.model_hint or resp_result.model_hint,
            confidence=max(req_result.confidence, resp_result.confidence),
            signals=req_result.signals + resp_result.signals,
            is_streaming=req_result.is_streaming,
        )
```

#### 2.3 Interfaces

| Interface | Type | Description |
|-----------|------|-------------|
| `request(flow)` | Callback | Called for each HTTP request |
| `response(flow)` | Callback | Called for each HTTP response |
| `done()` | Callback | Called when flow completes |

#### 2.4 Error Handling

| Error | Handling |
|-------|----------|
| Classification error | Log error, continue flow (don't block) |
| Vault write error | Log error, retry with backoff |
| TLS handshake failure | Log warning, pass through traffic |

---

### 3. Classifier Component

#### 3.1 Responsibility

Detect AI traffic by structural analysis, extract conversation text.

#### 3.2 Design

**Classification Algorithm:**

```python
def classify_request(self, url, host, method, headers, body) -> ClassificationResult:
    """
    Score-based classification algorithm.
    
    Scoring:
      - Each signal adds points to total score
      - Score >= threshold → AI detected
      - Confidence = score / max_possible_score
    """
    signals = []
    score = 0
    
    # Signal 1: HTTP Method (required)
    if method != "POST":
        return ClassificationResult(is_ai=False, ...)
    
    # Signal 2: Known domain (+15)
    if host in KNOWN_DOMAINS:
        score += 15
        signals.append(f"known_domain:{KNOWN_DOMAINS[host]}(+15)")
    
    # Signal 3: URL pattern (+6 to +10)
    for pattern, pattern_score in URL_PATTERNS:
        if pattern.search(url):
            score += pattern_score
            signals.append(f"url_pattern:{pattern}(+{pattern_score})")
            break
    
    # Signal 4: Headers (+2 to +4)
    if "application/json" in headers.get("content-type", ""):
        score += 2
        signals.append("json_content_type(+2)")
    
    if "text/event-stream" in headers.get("accept", ""):
        score += 4
        signals.append("sse_accept(+4)")
    
    # Signal 5: Body structure (+4 to +10 per field)
    body_json = parse_json(body)
    for field_name, field_score in REQUEST_FINGERPRINT_FIELDS.items():
        if field_name in body_json:
            score += field_score
            signals.append(f"req_field:{field_name}(+{field_score})")
    
    # Signal 6: Deep structure check (+10)
    if "messages" in body_json:
        if has_role_content_structure(body_json["messages"]):
            score += 10
            signals.append("messages_with_role_content(+10)")
    
    # Final classification
    confidence = min(score / 50.0, 1.0)
    is_ai = score >= CONFIDENCE_THRESHOLD
    
    return ClassificationResult(
        is_ai=is_ai,
        confidence=confidence,
        provider_hint=detected_provider,
        extracted_text=extracted_text,
        model_hint=detected_model,
        is_streaming=body_json.get("stream") is True,
        signals=signals,
    )
```

**Text Extraction:**

```python
def _extract_messages_text(self, messages: list) -> str:
    """
    Extract readable text from messages array.
    
    Input:
      [{"role": "user", "content": "Hello"},
       {"role": "assistant", "content": "Hi there!"}]
    
    Output:
      "[user]: Hello\n[assistant]: Hi there!"
    """
    parts = []
    for msg in messages:
        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        if isinstance(content, list):
            # Multimodal: extract text parts only
            content = "\n".join(
                part.get("text", "") 
                for part in content 
                if isinstance(part, dict) and part.get("type") == "text"
            )
        parts.append(f"[{role}]: {content}")
    return "\n".join(parts)


def _extract_sse_text(self, raw: str) -> str:
    """
    Reconstruct text from Server-Sent Events stream.
    
    Input:
      "data: {\"choices\": [{\"delta\": {\"content\": \"Hello\"}}]}\n
       data: {\"choices\": [{\"delta\": {\"content\": \" World\"}}]}\n
       data: [DONE]"
    
    Output:
      "Hello World"
    """
    full_text = []
    for line in raw.split("\n"):
        if line.startswith("data: "):
            data_str = line[6:].strip()
            if data_str == "[DONE]":
                continue
            try:
                data = json.loads(data_str)
                choices = data.get("choices", [])
                if choices:
                    delta = choices[0].get("delta", {})
                    content = delta.get("content", "")
                    if content:
                        full_text.append(content)
            except json.JSONDecodeError:
                continue
    return "".join(full_text)
```

#### 3.3 Data Structures

```python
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
```

#### 3.4 Configuration

```python
# Detection thresholds
CONFIDENCE_THRESHOLD = 18  # Minimum score to classify as AI

# Signal weights
REQUEST_FINGERPRINT_FIELDS = {
    "messages": 8,           # Universal AI pattern
    "max_tokens": 7,         # Generation parameter
    "temperature": 7,        # Sampling parameter
    "top_p": 7,              # Nucleus sampling
    "stream": 5,             # Streaming mode
    "model": 4,              # Model identifier
    # ... more fields
}

# URL patterns
URL_PATTERNS = [
    (r"/v\d+/chat/completions", 10),
    (r"/v\d+/completions", 8),
    (r"/chat/completions", 8),
    # ... more patterns
}
```

---

### 4. Vault Component

#### 4.1 Responsibility

Store, index, and retrieve captured conversations.

#### 4.2 Design

**Database Schema:**

```sql
-- Main conversation table
CREATE TABLE conversations (
    rowid           INTEGER PRIMARY KEY AUTOINCREMENT,
    id              TEXT UNIQUE NOT NULL,      -- SHA256 hash
    timestamp       TEXT NOT NULL,              -- ISO 8601 UTC
    provider        TEXT DEFAULT 'unknown',
    model           TEXT DEFAULT 'unknown',
    
    -- Request metadata
    request_host    TEXT,
    request_url     TEXT,
    request_method  TEXT,
    
    -- Extracted text (core value)
    prompt_text     TEXT,
    response_text   TEXT,
    
    -- Classification metadata
    confidence      REAL,
    signals         TEXT,                       -- JSON array
    is_streaming    INTEGER DEFAULT 0,
    
    -- Raw data (forensics)
    request_headers     TEXT,                   -- JSON
    request_body        BLOB,
    response_headers    TEXT,                   -- JSON
    response_body       BLOB,
    response_status     INTEGER,
    
    -- Computed fields
    prompt_hash     TEXT,                       -- SHA256 for dedup
    prompt_chars    INTEGER,
    response_chars  INTEGER,
    
    -- User annotations
    tags            TEXT DEFAULT '[]',          -- JSON array
    notes           TEXT DEFAULT '',
    flagged         INTEGER DEFAULT 0
);

-- Domain discovery
CREATE TABLE domains (
    domain          TEXT PRIMARY KEY,
    first_seen      TEXT,
    last_seen       TEXT,
    hit_count       INTEGER DEFAULT 0,
    is_ai           INTEGER DEFAULT 0,          -- 0=unknown, 1=confirmed, -1=not
    avg_confidence  REAL DEFAULT 0,
    provider_label  TEXT DEFAULT ''
);

-- Full-text search index
CREATE VIRTUAL TABLE IF NOT EXISTS conversations_fts USING fts5(
    prompt_text, 
    response_text, 
    provider, 
    model,
    content='conversations',
    content_rowid='rowid'
);

-- FTS sync triggers
CREATE TRIGGER conversations_ai AFTER INSERT ON conversations BEGIN
    INSERT INTO conversations_fts(rowid, prompt_text, response_text, provider, model)
    VALUES (new.rowid, new.prompt_text, new.response_text, new.provider, new.model);
END;
```

**Storage Operations:**

```python
class Vault:
    def store_conversation(self, **kwargs) -> str:
        """
        Store a conversation and return its ID.
        
        Idempotency:
          - Generates unique ID from timestamp + host + prompt_hash
          - Duplicate detection via prompt_hash
        """
        now = datetime.now(timezone.utc).isoformat()
        prompt_hash = hashlib.sha256(prompt_text.encode()).hexdigest()[:16]
        conv_id = hashlib.sha256(
            f"{now}:{request_host}:{prompt_hash}".encode()
        ).hexdigest()[:24]
        
        # Insert conversation
        self.conn.execute("""
            INSERT INTO conversations (...) VALUES (...)
        """, values)
        
        # Update domain tracking
        self.conn.execute("""
            INSERT INTO domains (...) 
            ON CONFLICT(domain) DO UPDATE SET ...
        """, domain_values)
        
        self.conn.commit()
        return conv_id
    
    def search(self, query: str, limit: int = 50) -> list:
        """
        Full-text search using FTS5.
        
        Query syntax:
          - Simple: "python"
          - Phrase: "\"machine learning\""
          - Boolean: "python AND javascript"
          - Prefix: "generat*"
        """
        rows = self.conn.execute("""
            SELECT c.* FROM conversations c
            JOIN conversations_fts fts ON c.rowid = fts.rowid
            WHERE conversations_fts MATCH ?
            ORDER BY c.timestamp DESC
            LIMIT ?
        """, (query, limit)).fetchall()
        return [dict(r) for r in rows]
    
    def export_conversations(self, format: str = "jsonl") -> str:
        """
        Export all conversations.
        
        Formats:
          - jsonl: One JSON object per line (streaming-friendly)
          - json: Pretty-printed JSON array
        """
        rows = self.conn.execute("""
            SELECT id, timestamp, provider, model,
                   prompt_text, response_text, confidence
            FROM conversations ORDER BY timestamp
        """).fetchall()
        
        if format == "jsonl":
            lines = [json.dumps(dict(r), ensure_ascii=False) for r in rows]
            return "\n".join(lines)
        else:
            return json.dumps([dict(r) for r in rows], indent=2)
```

#### 4.3 Interfaces

| Interface | Type | Description |
|-----------|------|-------------|
| `store_conversation(**kwargs)` | Method | Store conversation, return ID |
| `search(query, limit)` | Method | Full-text search |
| `recent(limit)` | Method | Get recent conversations |
| `get_conversation(id)` | Method | Get single conversation |
| `export_conversations(format)` | Method | Export all data |
| `stats()` | Method | Get storage statistics |

#### 4.4 Performance Optimization

| Optimization | Description |
|--------------|-------------|
| WAL mode | Write-Ahead Logging for concurrent access |
| Busy timeout | 5000ms timeout for lock contention |
| Indexed queries | All search fields indexed |
| FTS5 | Full-text search optimized |
| Connection pooling | Single shared connection |

---

### 5. Certificate Manager Component

#### 5.1 Responsibility

Generate, install, and manage CA certificates for TLS interception.

#### 5.2 Design

**Certificate Lifecycle:**

```python
class CertificateManager:
    """
    Manages mitmproxy CA certificate.
    
    Certificate location: ~/.mitmproxy/mitmproxy-ca-cert.pem
    This is mitmproxy's default location - no duplication.
    """
    
    def ensure_exists(self) -> bool:
        """
        Ensure CA certificate exists.
        
        If missing:
          1. Run mitmproxy briefly to generate cert
          2. Wait for cert file creation
          3. Verify cert validity
        """
        if self.exists():
            return True
        
        # Generate cert by running mitmproxy briefly
        subprocess.run([
            sys.executable, "-m", "mitmproxy.tools.main",
            "--set", f"confdir={self.cert_dir}",
            "-p", "0",  # Port 0 = no listening
            "-q",       # Quiet mode
        ], capture_output=True, timeout=10)
        
        return self.exists()
    
    def install_to_windows_store(self) -> Tuple[bool, str]:
        """
        Install certificate to Windows Trusted Root store.
        
        Stores:
          - Root (Trusted Root Certification Authorities)
          - CA (Intermediate Certification Authorities)
        
        Commands:
          certutil -addstore -f "Root" cert.cer
          certutil -addstore -f "CA" cert.cer
        """
        # Convert PEM to DER
        der_data = pem_to_der(self.cert_pem.read_text())
        self.cert_cer.write_bytes(der_data)
        
        # Install to stores
        result_root = subprocess.run([
            "certutil", "-addstore", "-f", "Root", 
            str(self.cert_cer)
        ], capture_output=True, text=True, timeout=30)
        
        result_ca = subprocess.run([
            "certutil", "-addstore", "-f", "CA",
            str(self.cert_cer)
        ], capture_output=True, text=True, timeout=30)
        
        # Verify installation
        installed_hash = self.get_installed_cert_hash()
        pem_hash = self.get_current_cert_hash()
        
        if pem_hash == installed_hash:
            return True, "Certificate installed (hash verified)"
        else:
            return False, "Hash mismatch after installation"
    
    def is_installed(self) -> bool:
        """
        Check if certificate is installed in Windows Root store.
        
        Command:
          certutil -store Root
        
        Checks for "mitmproxy" in certificate list.
        """
        result = subprocess.run(
            ["certutil", "-store", "Root"],
            capture_output=True, text=True, timeout=10
        )
        return "mitmproxy" in result.stdout.lower()
```

#### 5.3 Interfaces

| Interface | Type | Description |
|-----------|------|-------------|
| `ensure_exists()` | Method | Generate cert if missing |
| `install_to_windows_store()` | Method | Install to Windows trust store |
| `is_installed()` | Method | Check installation status |
| `uninstall()` | Method | Remove from trust store |
| `status()` | Method | Get detailed status |

---

## Data Design

### Data Entities

#### 1. Conversation

**Purpose:** Store captured AI conversation

**Attributes:**

| Attribute | Type | Description | Constraints |
|-----------|------|-------------|-------------|
| `id` | TEXT | Unique identifier | Primary key, SHA256 |
| `timestamp` | TEXT | Capture time | ISO 8601 UTC |
| `provider` | TEXT | AI provider name | Default: 'unknown' |
| `model` | TEXT | Model identifier | Default: 'unknown' |
| `request_host` | TEXT | Target hostname | |
| `request_url` | TEXT | Full request URL | |
| `request_method` | TEXT | HTTP method | Usually 'POST' |
| `prompt_text` | TEXT | User's prompt | Extracted |
| `response_text` | TEXT | AI's response | Extracted |
| `confidence` | REAL | Classification confidence | 0.0 - 1.0 |
| `signals` | TEXT | Detection signals | JSON array |
| `is_streaming` | INTEGER | Streaming flag | 0 or 1 |
| `request_headers` | TEXT | Request headers | JSON |
| `request_body` | BLOB | Raw request body | |
| `response_headers` | TEXT | Response headers | JSON |
| `response_body` | BLOB | Raw response body | |
| `response_status` | INTEGER | HTTP status code | |
| `prompt_hash` | TEXT | Prompt dedup hash | SHA256 prefix |
| `prompt_chars` | INTEGER | Prompt length | |
| `response_chars` | INTEGER | Response length | |
| `tags` | TEXT | User tags | JSON array |
| `notes` | TEXT | User notes | |
| `flagged` | INTEGER | Flagged for review | 0 or 1 |

**Relationships:**
- One-to-many with FTS index (via triggers)
- Many-to-one with Domain (via request_host)

#### 2. Domain

**Purpose:** Track discovered AI domains

**Attributes:**

| Attribute | Type | Description | Constraints |
|-----------|------|-------------|-------------|
| `domain` | TEXT | Domain name | Primary key |
| `first_seen` | TEXT | First detection | ISO 8601 UTC |
| `last_seen` | TEXT | Last detection | ISO 8601 UTC |
| `hit_count` | INTEGER | Total captures | |
| `is_ai` | INTEGER | AI confirmation | -1, 0, 1 |
| `avg_confidence` | REAL | Average confidence | 0.0 - 1.0 |
| `provider_label` | TEXT | Provider name | |

### Data Flow

**Capture Flow:**

```
1. User sends request
         
         
2. Network funnel redirects to proxy
         
         
3. TLS proxy decrypts request
         
         
4. Classifier analyzes request
    If AI: store classification
    If not AI: pass through
         
         
5. Request forwarded to AI provider
         
         
6. Response received from provider
         
         
7. TLS proxy decrypts response
         
         
8. Classifier analyzes response
    Extract response text
    Match with request
         
         
9. Vault stores conversation
    Generate unique ID
    Calculate hashes
    Insert to database
         
         
10. Response re-encrypted and sent to user
```

**Search Flow:**

```
1. User submits search query
         
         
2. Query parsed and validated
         
         
3. FTS5 index queried
    Tokenize query
    Match against index
    Rank by relevance
         
         
4. Results joined with main table
         
         
5. Results sorted by timestamp
         
         
6. Results returned to user
```

---

## Interface Design

### CLI Interface

**Commands:**

```bash
# Show status and statistics
aitk status

# Start capture
aitk start

# Stop capture
aitk stop

# View recent conversations
aitk recent [LIMIT]

# Show conversation details
aitk show <CONV_ID>

# Full-text search
aitk search <QUERY>

# Show providers
aitk providers [--refresh]

# Show discovered domains
aitk domains

# Export conversations
aitk export [--format=jsonl|json]

# Install certificates
aitk certs

# Run diagnostics
aitk diagnose

# Launch web UI
aitk webui [--host=127.0.0.1] [--port=8080]
```

### Programmatic API

**Python API:**

```python
from aitk import Vault, AITrafficClassifier, settings

# Initialize components
vault = Vault()
classifier = AITrafficClassifier()

# Classify traffic
result = classifier.classify_request(
    url="https://api.openai.com/v1/chat/completions",
    host="api.openai.com",
    method="POST",
    headers={"content-type": "application/json"},
    body=b'{"messages": [{"role": "user", "content": "Hello"}]}',
)

# Store conversation
conv_id = vault.store_conversation(
    request_host="api.openai.com",
    request_url="/v1/chat/completions",
    request_method="POST",
    request_headers={...},
    request_body=b'...',
    response_status=200,
    response_headers={...},
    response_body=b'...',
    prompt_text="[user]: Hello",
    response_text="[assistant]: Hi!",
    provider="OpenAI",
    model="gpt-4o",
    confidence=0.95,
    signals=["known_domain:OpenAI(+15)", ...],
    is_streaming=False,
)

# Search
results = vault.search("machine learning", limit=50)

# Export
data = vault.export_conversations(format="jsonl")
```

---

## Error Handling

### Error Categories

| Category | Examples | Handling Strategy |
|----------|----------|-------------------|
| **Critical** | Database corruption, certificate missing | Stop capture, alert user |
| **High** | Classification failure, vault write error | Log error, continue operation |
| **Medium** | Network timeout, rate limiting | Retry with backoff |
| **Low** | Missing optional field, deprecated API | Log warning, use default |

### Error Codes

```python
class ErrorCodes:
    # Capture errors (1000-1999)
    CAPTURE_PROXY_NOT_RUNNING = 1001
    CAPTURE_PORT_IN_USE = 1002
    CAPTURE_CERTIFICATE_MISSING = 1003
    
    # Classification errors (2000-2999)
    CLASSIFICATION_PARSE_ERROR = 2001
    CLASSIFICATION_EXTRACTION_ERROR = 2002
    
    # Storage errors (3000-3999)
    STORAGE_DATABASE_ERROR = 3001
    STORAGE_CONSTRAINT_VIOLATION = 3002
    STORAGE_DISK_FULL = 3003
    
    # Certificate errors (4000-4999)
    CERT_GENERATION_FAILED = 4001
    CERT_INSTALL_FAILED = 4002
    CERT_VERIFICATION_FAILED = 4003
```

### Retry Logic

```python
def retry_with_backoff(func, max_retries=3, base_delay=1.0):
    """
    Retry function with exponential backoff.
    
    Delays: 1s, 2s, 4s, 8s, ...
    """
    last_exception = None
    for attempt in range(max_retries):
        try:
            return func()
        except Exception as e:
            last_exception = e
            delay = base_delay * (2 ** attempt)
            logger.warning(f"Attempt {attempt+1} failed: {e}, retrying in {delay}s")
            time.sleep(delay)
    
    raise last_exception
```

---

## Testing Strategy

### Test Categories

| Category | Scope | Tools | Coverage Target |
|----------|-------|-------|-----------------|
| **Unit Tests** | Individual functions | pytest | 80%+ |
| **Integration Tests** | Component interactions | pytest, httpx | Critical paths |
| **End-to-End Tests** | Full capture pipeline | pytest, mitmproxy | Happy paths |
| **Performance Tests** | Latency, throughput | pytest-benchmark | Key metrics |
| **Security Tests** | TLS interception, cert handling | Manual, OWASP | Critical vulnerabilities |

### Test Examples

**Unit Test:**

```python
def test_classify_openai_request():
    classifier = AITrafficClassifier()
    
    result = classifier.classify_request(
        url="https://api.openai.com/v1/chat/completions",
        host="api.openai.com",
        method="POST",
        headers={"content-type": "application/json"},
        body=b'{"messages": [{"role": "user", "content": "Hello"}], "model": "gpt-4"}',
    )
    
    assert result.is_ai is True
    assert result.confidence > 0.8
    assert result.provider_hint == "OpenAI"
    assert "Hello" in result.extracted_text
```

**Integration Test:**

```python
def test_capture_pipeline():
    """Test full capture pipeline with mock server."""
    
    # Start mock AI server
    server = MockAIServer()
    server.start()
    
    # Start capture
    capture = UniversalAICapture()
    
    # Send request through capture
    response = send_request_through_proxy(
        url="http://localhost:8080/v1/chat",
        body={"messages": [{"role": "user", "content": "Test"}]},
    )
    
    # Verify stored in vault
    vault = Vault()
    conversations = vault.recent(limit=1)
    
    assert len(conversations) == 1
    assert conversations[0]["provider"] == "MockAI"
    assert "Test" in conversations[0]["prompt_text"]
    
    server.stop()
```

---

## References

- [Architecture Overview](./01-architecture-overview.md)
- [Data Acquisition Pipeline](../data-acquisition/01-traffic-interception.md)
- [Component Reference](../components/)
- [MITMProxy Addon Documentation](https://docs.mitmproxy.org/stable/addons-api/)
- [SQLite FTS5 Documentation](https://www.sqlite.org/fts5.html)
