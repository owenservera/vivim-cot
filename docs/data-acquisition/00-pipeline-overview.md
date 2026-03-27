# Data Acquisition Pipeline

This section describes the complete data acquisition pipeline, from network traffic interception to conversation storage.

---

## Pipeline Overview

```

                    DATA ACQUISITION PIPELINE                            

                                                                         
                          
     Network   [Start]    TLS      [Start]  Classifier               
    Funnel            Proxy             Engine                   
                                                                 
   • Redirect        • Decrypt         • Detect AI               
     HTTPS           • Inspect         • Extract                 
   • Port 443        • Re-encrypt      • Score                   
                          
                                                                       
                                                                       
                          
      Query        Vault       Storage                 
    Interface         (SQLite)           Engine                  
                                                                 
   • Search          • Store           • Serialize               
   • Export          • Index           • Write                   
   • Stats           • Dedup           • Commit                  
                          
                                                                         

```

### Pipeline Stages

| Stage | Component | Responsibility | Latency |
|-------|-----------|----------------|---------|
| **1** | Network Funnel | Redirect traffic to proxy | < 1ms |
| **2** | TLS Proxy | Decrypt/encrypt HTTPS | 5-15ms |
| **3** | Classifier | Detect AI, extract text | 15-35ms |
| **4** | Storage | Serialize and write to DB | 3-10ms |
| **Total** | | | **25-60ms** |

---

## Pipeline Documents

### 1. [Traffic Interception](./01-traffic-interception.md)

Network-level traffic redirection using platform-specific mechanisms:
- Windows: System proxy + WinDivert
- Linux: iptables/nftables
- macOS: pf (packet filter)

### 2. [TLS Decryption](./02-tls-decryption.md)

Certificate management and TLS interception:
- CA certificate generation
- Certificate installation
- On-the-fly certificate generation for target domains
- Re-encryption and forwarding

### 3. [Request Classification](./03-request-classification.md)

AI traffic detection and classification:
- Structural analysis algorithm
- Signal scoring system
- Provider detection
- Text extraction from requests

### 4. [Response Processing](./04-response-processing.md)

Response handling and conversation reconstruction:
- Response classification
- Text extraction from various formats
- Streaming response handling
- Request-response matching

### 5. [Streaming Support](./05-streaming-support.md)

Server-Sent Events (SSE) and streaming conversation capture:
- SSE stream detection
- Stream reconstruction
- Incomplete stream handling
- Real-time text extraction

---

## Data Flow Sequence

### Complete Capture Flow

```

                        CAPTURE FLOW SEQUENCE                             

                                                                          
  User Application                    AITK Proxy                      AI Provider
                                                                           
         1. HTTPS POST /v1/chat                                           
       [Start]                                  
                                                                           
         2. TLS Handshake                                                 
       [Start]                                  
            (mitmproxy CA cert)                                            
                                                                           
         3. Decrypted Request                                             
                                                                           
                                           4. classify_request()           
                                           • Check method (POST)           
                                           • Check domain                  
                                           • Check URL pattern             
                                           • Parse body JSON               
                                           • Score AI fingerprints         
                                           • Extract prompt text           
                                                                           
                                           5. Store classification         
                                              pending[flow.id] = result    
                                                                           
         6. Re-encrypted Request                                          
       [Start]
                                                                           
                                           7. AI Processing                
                                              (external to AITK)           
                                                                           
         8. HTTPS Response                                                
       
                                                                           
         9. Decrypted Response                                            
                                                                           
                                           10. classify_response()         
                                           • Retrieve request result       
                                           • Check status code             
                                           • Parse response JSON           
                                           • Extract response text         
                                           • Detect streaming              
                                                                           
                                           11. store_conversation()        
                                           • Generate ID                   
                                           • Calculate hashes              
                                           • Insert to SQLite              
                                           • Update FTS index              
                                           • Track domain                  
                                                                           
         12. Re-encrypted Response                                        
                                         
                                                                           
         13. Display to User                                              
                                                                           
                                                                           
                                                                          

```

---

## Component Interaction

### Request Flow

```python
# 1. Network funnel redirects traffic
#    (iptables, pf, or system proxy)

# 2. mitmproxy receives HTTPS request
@mitmproxy.request
def request(flow):
    # 3. Check if POST request
    if flow.request.method != "POST":
        return  # Not AI traffic
    
    # 4. Classify request
    result = classifier.classify_request(
        url=flow.request.path,
        host=flow.request.host,
        method=flow.request.method,
        headers=dict(flow.request.headers),
        body=flow.request.content or b"",
    )
    
    # 5. Log classification
    logger.info(f"Classification: is_ai={result.is_ai}, "
                f"confidence={result.confidence:.0%}, "
                f"signals={result.signals[:5]}")
    
    # 6. Store for response matching
    if result.is_ai:
        pending_flows[flow.id] = result
        logger.info(f"AI REQUEST: {result.provider_hint} | "
                    f"model={result.model_hint or '?'}")
    
    # 7. Request continues to destination (unchanged)
```

### Response Flow

```python
# 8. mitmproxy receives HTTPS response
@mitmproxy.response
def response(flow):
    # 9. Retrieve stored request classification
    request_result = pending_flows.pop(flow.id, None)
    if request_result is None:
        return  # Not AI traffic
    
    # 10. Classify response
    response_result = classifier.classify_response(
        status_code=flow.response.status_code,
        headers=dict(flow.response.headers),
        body=flow.response.content or b"",
        request_was_ai=True,
    )
    
    # 11. Extract text
    prompt_text = request_result.extracted_text
    response_text = response_result.extracted_text
    
    # 12. Determine provider and model
    provider = (
        request_result.provider_hint or
        KNOWN_DOMAINS.get(flow.request.host, "") or
        flow.request.host
    )
    model = request_result.model_hint or response_result.model_hint
    
    # 13. Calculate confidence
    confidence = max(request_result.confidence, response_result.confidence)
    signals = request_result.signals + response_result.signals
    
    # 14. Store to vault
    conv_id = vault.store_conversation(
        request_host=flow.request.host,
        request_url=flow.request.path,
        request_method=flow.request.method,
        request_headers=dict(flow.request.headers),
        request_body=flow.request.content or b"",
        response_status=flow.response.status_code,
        response_headers=dict(flow.response.headers),
        response_body=flow.response.content or b"",
        prompt_text=prompt_text,
        response_text=response_text,
        provider=provider,
        model=model,
        confidence=confidence,
        signals=signals,
        is_streaming=request_result.is_streaming,
    )
    
    # 15. Log storage
    logger.info(f"Stored conversation {conv_id}: "
                f"{provider}/{model} @ {flow.request.host}")
    
    # 16. Response continues to user (unchanged)
```

---

## Error Handling

### Error Categories

| Error Type | Component | Handling |
|------------|-----------|----------|
| **Network Redirect Failed** | Network Funnel | Log error, continue in proxy-only mode |
| **TLS Handshake Failed** | TLS Proxy | Log warning, pass through traffic |
| **Classification Error** | Classifier | Log error, continue flow (don't block) |
| **Text Extraction Error** | Classifier | Log warning, store empty text |
| **Database Write Error** | Vault | Retry with backoff, log error |
| **Disk Full** | Vault | Alert user, pause capture |

### Error Recovery

```python
def safe_store_conversation(vault, **kwargs):
    """Store conversation with error handling and retry."""
    max_retries = 3
    base_delay = 1.0
    
    for attempt in range(max_retries):
        try:
            return vault.store_conversation(**kwargs)
        except sqlite3.OperationalError as e:
            if "database is locked" in str(e):
                delay = base_delay * (2 ** attempt)
                logger.warning(f"Database locked, retrying in {delay}s")
                time.sleep(delay)
            else:
                raise
        except Exception as e:
            logger.error(f"Storage error: {e}")
            # Don't block traffic - log and continue
            return None
    
    logger.error("Failed to store conversation after retries")
    return None
```

---

## Performance Optimization

### Latency Optimization

| Optimization | Description | Impact |
|--------------|-------------|--------|
| **Connection Pooling** | Single shared SQLite connection | -5ms per write |
| **WAL Mode** | Write-Ahead Logging | Better concurrent access |
| **In-Memory Classification** | No I/O during classification | < 50ms classification |
| **Async Logging** | Non-blocking log writes | No I/O blocking |
| **Efficient JSON Parsing** | Single-pass body parsing | -10ms per request |

### Throughput Optimization

| Optimization | Description | Impact |
|--------------|-------------|--------|
| **Batch Domain Updates** | Single query for domain tracking | -3ms per request |
| **Prepared Statements** | Reuse SQL statement handles | -2ms per write |
| **Index Optimization** | Targeted indexes for common queries | Faster search |
| **Text Truncation** | Store previews for list views | Faster reads |

---

## Monitoring & Observability

### Key Metrics

| Metric | Description | Target |
|--------|-------------|--------|
| **Capture Rate** | Conversations captured per minute | 10-100/min |
| **Classification Accuracy** | % of correct AI detections | > 95% |
| **False Positive Rate** | % of non-AI marked as AI | < 1% |
| **Average Latency** | End-to-end capture latency | < 100ms |
| **Storage Success Rate** | % of successful writes | > 99.9% |

### Logging

```python
# Log levels
DEBUG:   Detailed classification signals, SQL queries
INFO:    Conversation captured, provider detected
WARNING: Classification borderline, retry attempts
ERROR:   Storage failures, certificate errors
CRITICAL: Database corruption, system failure

# Example log output
[INFO] AI REQUEST: OpenAI | conf=95% | model=gpt-4o
[DEBUG] Signals: known_domain:OpenAI(+15), url_pattern:/v1/chat/completions(+10), ...
[INFO] Stored conversation abc123: OpenAI/gpt-4o @ api.openai.com
```

### Diagnostics

```bash
# Run diagnostics
aitk diagnose

# Output:

              AITK Diagnostic Results               

 Test          Status     Message     Fix       

 [!] Proxy     PASS       mitmproxy             
 Process                  running               

 [!] Proxy     PASS       Port 8080             
 Port                     listening             

 [!] CA        PASS       CA cert in            
 Certificate              Windows               
                          store                 

 [M] Vault     WARN       No data     Capture   
 Database                 captured    some AI   
                          yet         traffic   

```

---

## Configuration

### Pipeline Configuration

```yaml
# ~/.aitk/config.yaml

capture:
  # Network funnel settings
  mode: proxy  # proxy, windivert, or both
  
  # Proxy settings
  proxy:
    port: 8080
    host: "127.0.0.1"
    transparent: false  # Linux/macOS only
  
  # WinDivert settings (Windows)
  windivert:
    enabled: false
    ports: [80, 443]
    filter: "tcp.DstPort == 443"

detection:
  # Classification threshold
  confidence_threshold: 0.6
  
  # Custom detection rules
  custom_domains:
    "api.custom-ai.com": "CustomAI"
  custom_url_patterns:
    - pattern: "/api/v2/generate"
      score: 8

storage:
  # Database location
  database_path: null  # Default: ~/.aitk/vault.db
  
  # Retention policy
  retention:
    max_age_days: 0      # 0 = forever
    max_size_mb: 0       # 0 = unlimited
    cleanup_interval_hours: 24
```

---

## Troubleshooting

### Common Issues

#### 1. Traffic Not Being Captured

**Symptoms:**
- No conversations appearing in `aitk recent`
- Proxy running but no detection

**Diagnosis:**
```bash
# Check proxy status
aitk status

# Check system proxy settings
# Windows: Internet Options → LAN Settings
# Linux: echo $HTTP_PROXY
# macOS: networksetup -getwebproxy "Wi-Fi"

# Check if traffic is reaching proxy
tail -f ~/.aitk/logs/aitk_capture.log
```

**Solutions:**
- Ensure system proxy is enabled
- Check browser proxy settings
- Disable browser DoH (DNS over HTTPS)
- Block QUIC protocol (UDP 443)

#### 2. Certificate Errors

**Symptoms:**
- Browser showing certificate warnings
- HTTPS connections failing

**Diagnosis:**
```bash
# Check certificate installation
aitk certs --status

# Check certificate in store
# Windows: certutil -store Root
# Linux: openssl x509 -in ~/.mitmproxy/mitmproxy-ca-cert.pem -text
```

**Solutions:**
- Reinstall certificates: `aitk certs --install`
- Restart browser completely
- Clear SSL state in browser

#### 3. High Latency

**Symptoms:**
- Noticeable slowdown in browsing
- Requests taking > 500ms

**Diagnosis:**
```bash
# Check system resources
# Windows: Task Manager
# Linux: top, htop

# Check database size
sqlite3 ~/.aitk/vault.db "SELECT COUNT(*) FROM conversations;"

# Check log for errors
grep ERROR ~/.aitk/logs/*.log
```

**Solutions:**
- Reduce database size (export and prune)
- Increase system resources
- Check for disk I/O bottlenecks

---

## References

- [Architecture Overview](../architecture/01-architecture-overview.md)
- [Classifier Module](../components/classifier-module.md)
- [Vault Module](../components/vault-module.md)
- [Capture Module](../components/capture-module.md)
