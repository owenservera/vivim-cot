# Architecture Overview

**Version:** 2.0.0  
**Last Updated:** March 2026  
**Status:** Production

---

## Executive Summary

The **Universal AI Text Data Sovereignty Toolkit (AITK)** is a provider-agnostic system for capturing, classifying, and storing all AI conversations that pass through your network. Unlike traditional API-specific solutions, AITK operates at the **network chokepoint** where all AI traffic must pass, enabling universal detection without maintaining provider-specific adapters.

### Core Philosophy

```
EVERY AI provider on Earth — Western, Asian, future, unknown —
does exactly ONE thing with your text:

    YOUR TEXT → HTTPS POST (JSON) → their server → HTTPS RESPONSE (JSON) → your screen

That's it. OpenAI, Anthropic, Qwen, Kimi, Moonshot, Ernie, DeepSeek,
Zhipu, Mistral, Cohere — ALL of them.

You don't build 50 adapters.
You build ONE NET at the chokepoint where ALL text must pass.
```

---

## System Architecture

### High-Level Diagram

```

                           USER DEVICES                                  
           
   Browser     CLI Tool     Mobile      Desktop Apps           
  ChatGPT       curl         App        VS Code, Office...     
           
                                                                    

                                                      
        
                                      
                                      

                      NETWORK INTERCEPTION LAYER                         
                                                                         
     
    CHOKEPOINT 1: Network Funnel                                       
    • iptables/pf/nftables rules                                       
    • Forces ALL port 443 traffic through proxy                        
    • Nothing bypasses this layer                                      
     
                                                                        
                                                                        
     
    CHOKEPOINT 2: TLS Interception Proxy (mitmproxy)                  
    • Local CA certificate (user-installed)                           
    • Decrypts HTTPS → Plain text                                     
    • Passes to classifier                                            
    • Re-encrypts and forwards to destination                         
     
                                                                        
                                                                        
     
    CHOKEPOINT 3: DNS Sinkhole                                        
    • Logs all domain resolutions                                     
    • Auto-discovers new AI provider domains                          
    • Builds provider intelligence                                    
     
                                                                         

                              
                              

                      CLASSIFICATION LAYER                               
                                                                         
     
    AITrafficClassifier                                               
                                                 
    • Structural analysis (not provider lists)                        
    • Detects AI conversation patterns                                
    • Extracts: prompt, response, provider, model                     
    • Confidence scoring (0.0 - 1.0)                                  
    • Streaming detection (SSE)                                       
     
                                                                        
                                                                        
     
    WebUIClassifier                                                   
                                                       
    • Detects web-based AI interfaces                                 
    • ChatGPT web, Claude web, Gemini web                             
    • Pattern-based URL and DOM analysis                              
     
                                                                         

                              
                              

                      STORAGE LAYER                                      
                                                                         
     
    Local Vault (SQLite)                                              
                                                   
    • All data stays LOCAL                                            
    • Full conversation storage                                       
    • Raw HTTP data for forensics                                     
    • Full-text search (FTS5)                                         
    • Domain discovery tracking                                       
     
                                                                        
                                                                        
     
    Optional: VIVIM Sync                                              
                                                    
    • Batch sync to central platform                                  
    • Schema transformation                                           
    • Idempotency handling                                            
    • Retry with backoff                                              
     
                                                                         

                              
                              
                    
                        INTERNET       ← Traffic exits normally
                      (AI Providers)     after logging
                    
```

---

## Architectural Principles

### 1. Chokepoint Architecture

Rather than building adapters for each AI provider, AITK operates at the **network layer** where all traffic must pass. This provides:

- **Universal Coverage**: Works with any provider, known or unknown
- **Future-Proof**: Automatically captures new providers without code changes
- **Zero Integration**: No API keys, SDKs, or provider relationships needed

### 2. Structural Detection

AI conversations have a **universal fingerprint** regardless of provider:

| Signal | Description | Confidence |
|--------|-------------|------------|
| `messages` array | Role-based conversation structure | High |
| `max_tokens` | Generation parameter | High |
| `temperature` | Sampling parameter | High |
| `top_p` | Nucleus sampling | High |
| `stream: true` | Streaming mode | Medium |
| `model` | Model identifier | Medium |
| `/v1/chat/completions` | URL pattern | High |

**Example Detection Flow:**

```
Request: POST https://api.unknown-ai.com/v1/chat
Body: {"messages": [{"role": "user", "content": "Hello"}], "max_tokens": 100}

Signals detected:
   POST method (+0)
   URL pattern /v1/chat (+6)
   JSON content-type (+2)
   'messages' field (+8)
   'max_tokens' field (+7)
   messages[].role + content (+10)
  
Total score: 33/50 → Confidence: 0.66 → AI DETECTED
```

### 3. Data Sovereignty

All captured data is stored **locally first**:

- **SQLite Database**: `~/.aitk/vault.db` (Linux/macOS) or `%LOCALAPPDATA%\aitk\vault.db` (Windows)
- **Full Control**: User decides when/if to sync to external systems
- **Forensics**: Raw HTTP data preserved for debugging
- **Privacy**: No data leaves device without explicit user action

### 4. Graceful Degradation

The system continues to function with partial capabilities:

| Component Failure | Degradation |
|-------------------|-------------|
| Certificate not installed | Can't decrypt HTTPS (capture fails) |
| Classifier error | Traffic passes through unaffected |
| Vault full | Oldest data pruned based on retention policy |
| Network funnel fails | Proxy mode still works for configured apps |

---

## Component Architecture

### 1. Network Interception

#### 1.1 Network Funnel (Platform-Specific)

**Windows:**
- System proxy configuration via registry
- WinDivert for kernel-level capture (optional)
- Browser policy enforcement (DoH/QUIC blocking)

**Linux:**
- iptables/nftables REDIRECT rules
- Transparent proxy mode
- System-wide or per-user configuration

**macOS:**
- pf (packet filter) rules
- NetworkSetup command-line tool
- System proxy configuration

#### 1.2 TLS Interception (mitmproxy)

```

                    mitmproxy Architecture                   

                                                             
  Client HTTPS[Start] mitmproxy HTTPS[Start] Server            
                                                           
                         [Start] UniversalAICapture addon     
                                                          
                                                          
                                          
                           Classifier                   
                                          
                                                          
                                                          
                                          
                             Vault                      
                                          
                                                           
    
  (re-encrypted traffic continues to server)                
                                                             

```

**Key Features:**
- On-the-fly certificate generation
- Configurable SSL/TLS versions
- HTTP/2 and HTTP/1.1 support
- WebSocket and SSE streaming support

### 2. Classification Engine

#### 2.1 AITrafficClassifier

```python
class AITrafficClassifier:
    """
    Provider-agnostic AI traffic detector.
    
    Detects AI conversations by STRUCTURE, not provider lists.
    """
    
    # Request classification
    def classify_request(self, url, host, method, headers, body) -> ClassificationResult
    
    # Response classification
    def classify_response(self, status_code, headers, body, request_was_ai) -> ClassificationResult
    
    # Text extraction (universal)
    def _extract_messages_text(messages: list) -> str
    def _extract_response_text(data: dict) -> str
    def _extract_sse_text(raw: str) -> str
```

**Classification Signals:**

| Category | Signals | Weight |
|----------|---------|--------|
| **HTTP Method** | POST only | Required |
| **Domain** | Known AI domains | +15 |
| **URL Pattern** | `/v1/chat/completions`, etc. | +6 to +10 |
| **Headers** | Content-Type, Accept, Auth | +2 to +4 |
| **Body Structure** | AI-specific JSON fields | +4 to +10 |
| **Model Name** | GPT, Claude, Gemini, etc. | +5 |

#### 2.2 WebUIClassifier

Detects web-based AI interfaces (ChatGPT, Claude, Gemini web UIs):

```python
class WebUIClassifier:
    """
    Detects AI web interfaces by URL patterns and page structure.
    """
    
    def classify(self, host, path, method, headers, body) -> ClassificationResult
```

**Detection Methods:**
- URL patterns: `/chat/`, `/.ai/`, `/assistant/`
- Page titles: "ChatGPT", "Claude", "AI Assistant"
- JavaScript bundle analysis
- DOM structure patterns

### 3. Storage Engine (Vault)

#### 3.1 Database Schema

```sql
-- Core conversation storage
CREATE TABLE conversations (
    id              TEXT PRIMARY KEY,
    timestamp       TEXT NOT NULL,
    provider        TEXT,
    model           TEXT,
    
    -- Request data
    request_host    TEXT,
    request_url     TEXT,
    request_method  TEXT,
    
    -- The actual text (what you care about)
    prompt_text     TEXT,
    response_text   TEXT,
    
    -- Classification metadata
    confidence      REAL,
    signals         TEXT,  -- JSON array
    is_streaming    INTEGER,
    
    -- Full raw data (for forensics)
    request_headers     TEXT,  -- JSON
    request_body        BLOB,
    response_headers    TEXT,  -- JSON
    response_body       BLOB,
    response_status     INTEGER,
    
    -- Computed
    prompt_hash     TEXT,   -- SHA256 for dedup
    prompt_chars    INTEGER,
    response_chars  INTEGER,
    
    -- User annotations
    tags            TEXT,
    notes           TEXT,
    flagged         INTEGER
);

-- Domain discovery
CREATE TABLE domains (
    domain          TEXT PRIMARY KEY,
    first_seen      TEXT,
    last_seen       TEXT,
    hit_count       INTEGER,
    is_ai           INTEGER,  -- 0=unknown, 1=confirmed, -1=not
    avg_confidence  REAL,
    provider_label  TEXT
);

-- Full-text search
CREATE VIRTUAL TABLE conversations_fts USING fts5(
    prompt_text, response_text, provider, model,
    content='conversations',
    content_rowid='rowid'
);
```

#### 3.2 Storage Features

| Feature | Description |
|---------|-------------|
| **Local-First** | All data stored on-device first |
| **Full-Text Search** | FTS5-powered search across all conversations |
| **Deduplication** | SHA256 hash prevents duplicate storage |
| **Retention Policies** | Configurable age and size limits |
| **Backup Support** | Optional automated backups |
| **Export** | JSON/JSONL export for portability |

### 4. Certificate Management

#### 4.1 CA Certificate Lifecycle

```

              Certificate Installation Flow                  

                                                             
  1. Check if mitmproxy CA exists (~/.mitmproxy/)           
                                                            
          NO [Start] Generate new CA                           
                  • mitmproxy startup                       
                  • Creates: mitmproxy-ca-cert.pem          
                                                            
          YES [Start] Continue                                 
                                                            
  2. Convert PEM to DER (Windows)                           
                                                            
  3. Install to Windows Certificate Stores                  
          Root/LocalMachine                                
          CA/LocalMachine                                  
          Root/CurrentUser                                 
          CA/CurrentUser                                   
                                                            
  4. Set environment variables                              
          SSL_CERT_FILE                                    
          REQUESTS_CA_BUNDLE                               
          CURL_CA_BUNDLE                                   
                                                            
  5. Verify installation                                    
         • Check cert hash matches                           
         • Test HTTPS interception                           
                                                             

```

#### 4.2 Trust Model

**User Responsibility:**
- Install CA certificate to system trust store
- Maintain certificate security
- Revoke certificate if compromised

**System Guarantees:**
- Certificate never leaves local machine
- Private key never exposed to network
- Automatic renewal before expiration

---

## Deployment Architectures

### 1. Single-User Desktop (Recommended)

```

         User's Desktop/Laptop           
                                         
     
    Browser/App                       
     
                                        
     
    AITK Proxy (localhost:8080)       
    • mitmproxy                       
    • UniversalAICapture              
     
                                        
     
    Local Vault (SQLite)              
     
                                         

```

**Characteristics:**
- All-in-one deployment
- No network configuration
- Ideal for individual users

### 2. Network-Wide Capture (Advanced)

```

                      Home/Office Network                     

                                                              
                    
   Laptop    Phone     Tablet     PC                
                    
                                                          
                         
                                                             
                                    
                 Gateway/Router                            
                 (iptables redirect)                       
                                    
                                                             
                                    
                 AITK Server                               
                 • mitmproxy                               
                 • Classifier                              
                 • Vault                                   
                                    
                                                             
                                    
                 Internet                                  
                 (AI Providers)                            
                                    
                                                              

```

**Characteristics:**
- Captures all devices on network
- Requires gateway configuration
- Centralized storage

### 3. Hybrid (Local + Sync)

```
        
      Local Device                          VIVIM Platform 
                                                           
       HTTPS    
    AITK Capture            [Start]    Ingest     
    Local Vault                  Sync      API        
                
                                                          
  • Real-time capture                       
  • Immediate local backup                   Central    
  • Batch sync every 5s                      Database   
                                            
        
```

**Characteristics:**
- Local-first with optional cloud sync
- Batch uploads for efficiency
- Resilient to network failures

---

## Performance Characteristics

### Latency

| Operation | Target | Typical |
|-----------|--------|---------|
| Request classification | < 50ms | 15-25ms |
| Response classification | < 50ms | 20-35ms |
| Vault write | < 10ms | 3-8ms |
| Full round-trip overhead | < 100ms | 40-70ms |

### Throughput

| Metric | Value |
|--------|-------|
| Max requests/second | 500+ |
| Max concurrent connections | 100+ |
| Max body size | 10 MB (configurable) |
| Database size | Unlimited (pruning optional) |

### Resource Usage

| Resource | Typical | Peak |
|----------|---------|------|
| Memory | 150-250 MB | 500 MB |
| CPU | 2-5% | 15% |
| Disk (per day) | 50-200 MB | 1 GB+ |

---

## Security Considerations

### Trust Boundaries

```

                    Security Trust Model                     

                                                             
     
    TRUSTED: Local Machine                                
    • AITK processes                                      
    • Local Vault (SQLite)                                
    • CA certificate store                                
    • User applications                                   
     
                                                            
                           TLS                              
                                                            
     
    SEMI-TRUSTED: Network Path                            
    • Local network (LAN)                                 
    • ISP infrastructure                                  
    • CDN/edge networks                                   
     
                                                            
                           TLS                              
                                                            
     
    EXTERNAL: AI Provider Servers                         
    • OpenAI, Anthropic, Google, etc.                     
    • Chinese providers (Qwen, Ernie, etc.)               
    • Unknown/future providers                            
     
                                                             

```

### Data Protection

| Data State | Protection |
|------------|------------|
| **In Transit (internal)** | Localhost only (no encryption) |
| **In Transit (external)** | TLS 1.3 to AI providers |
| **At Rest (Vault)** | SQLite file permissions |
| **At Rest (optional)** | SQLCipher encryption |
| **Certificates** | OS keychain protection |

### Attack Surface

| Vector | Mitigation |
|--------|------------|
| MITM proxy compromise | Localhost binding only |
| Certificate theft | OS-level protection |
| Vault data exfiltration | File permissions, optional encryption |
| DoS on classifier | Request size limits, timeouts |

---

## Provider Detection: Dynamic (LiteLLM-Powered)

> **IMPORTANT**: Provider domains are **NOT hardcoded**. AITK dynamically syncs with [LiteLLM's maintained provider registry](https://github.com/BerriAI/litellm/blob/main/model_prices_and_context_window.json) to support 100+ providers automatically.

### How It Works

```
┌─────────────────────────────────────────────────────────────────┐
│              DYNAMIC PROVIDER DETECTION                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  1. LiteLLM Registry (GitHub)                                   │
│     • 100+ providers                                            │
│     • Community-maintained                                      │
│     • Updated regularly                                         │
│                                                                 │
│  2. AITK Sync (Every 24 hours)                                  │
│     • Fetches provider data                                     │
│     • Extracts API domains                                      │
│     • Updates classifier at runtime                             │
│                                                                 │
│  3. Classification                                              │
│     • Uses dynamic domain list                                  │
│     • +15 points for known domains                              │
│     • Falls back to structural analysis                         │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Sync Command

```bash
# Sync provider list (auto-runs on startup)
aitk providers --refresh

# Show statistics
aitk providers --stats

# Output example:
# Total domains: 150
# Unique providers: 85
# Last sync: 2026-03-27T10:00:00
```

### Supported Providers (Sample)

**Western**: OpenAI, Anthropic, Google, Azure, Cohere, Mistral, Groq, Perplexity, Fireworks, Together AI, Replicate, HuggingFace

**Chinese**: Qwen/Alibaba, Kimi/Moonshot, Ernie/Baidu, Zhipu/GLM, DeepSeek, MiniMax, 01.AI/Yi

**Platforms**: NVIDIA, Databricks, Snowflake, IBM Watsonx, AI21, Baseten, vLLM

**And 80+ more...** (automatically loaded from LiteLLM)

---

## Extensibility

### Adding Custom Detection Rules

```python
# Custom URL patterns (in addition to LiteLLM providers)
URL_PATTERNS = [
    (r"/api/custom-ai/.*", 8),  # Custom AI endpoint
]

# Custom domain labels (overrides LiteLLM for specific domains)
# Note: Most domains auto-loaded from LiteLLM
CUSTOM_DOMAINS = {
    "api.mycompany.com": "MyCompany AI",
}

# Custom body field detection
REQUEST_FINGERPRINT_FIELDS = {
    "custom_ai_param": 6,
}
```

### Manual Provider Sync

```python
# LiteLLM integration for provider sync
from aitk.providers.litellm_sync import LiteLLMProviderSync

sync = LiteLLMProviderSync()

# Update domains (returns count of new domains added)
count = sync.update_classifier_domains(force_refresh=True)
print(f"Added {count} new providers")

# Get statistics
stats = sync.get_provider_stats()
print(f"Total domains: {stats['total_domains']}")
print(f"Unique providers: {stats['unique_providers']}")
```

### Custom Storage Backends

```python
# Implement custom storage
class CustomVault:
    def store_conversation(self, **kwargs):
        # Your storage logic here
        pass
    
    def search(self, query: str, limit: int = 50) -> list:
        # Your search logic here
        pass
```

---

## Future Architecture Considerations

### Planned Enhancements

1. **Multi-Instance Clustering**: Horizontal scaling for high-traffic environments
2. **Real-Time Streaming API**: WebSocket-based live conversation feed
3. **Plugin System**: Third-party classification and storage plugins
4. **Edge Deployment**: Containerized deployment for Kubernetes
5. **Advanced Analytics**: Built-in usage analytics and cost tracking

### Research Areas

1. **Encrypted Traffic Analysis**: Detection without full TLS decryption
2. **ML-Based Classification**: Neural network classifier for ambiguous traffic
3. **Protocol Evolution**: Support for HTTP/3 and QUIC
4. **Mobile Integration**: Native iOS/Android capture agents

---

## References

- [Data Acquisition Pipeline](./03-data-flow-architecture.md)
- [Security Architecture](./04-security-architecture.md)
- [Solution Design](./02-solution-design.md)
- [MITMProxy Documentation](https://docs.mitmproxy.org/)
- [SQLite FTS5 Documentation](https://www.sqlite.org/fts5.html)
