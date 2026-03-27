# Unified Routing Architecture: AITK + LiteLLM → VIVIM

**Document Version:** 1.0  
**Created:** 2026-03-27  
**Status:** Design Phase  

---

## Executive Summary

This document describes the **unified routing architecture** that connects:

1. **AITK (Capture Layer)** - Universal AI traffic interception
2. **LiteLLM (Provider Abstraction)** - 100+ AI provider routing
3. **VIVIM (Application Layer)** - Conversation storage, memory extraction, user interface

The architecture enables:
- **Seamless data flow** from capture → storage → intelligence
- **Cost-optimized provider routing** for all AI operations
- **High availability** through automatic failover
- **Unified cost tracking** across the entire pipeline

---

## System Overview

```

                              USER INTERACTION LAYER                             

                                                                                 
               
      Browser         Mobile App       Desktop App       CLI Tool      
     ChatGPT           iOS/Android      Electron         curl/sdk      
     Claude                             VS Code                        
               
                                                                            

                                                                 
           
                                      
                                      

                              CAPTURE LAYER (AITK)                               

                                                                                 
   
                      AITK MITM Proxy (mitmproxy)                             
    • Intercepts HTTPS traffic on port 443                                    
    • TLS decryption with local CA                                              
    • UniversalAICapture addon                                                  
   
                                                                                
                                                                                
   
                      AITrafficClassifier                                     
    • Structural AI detection (provider-agnostic)                             
    • Extracts: prompt, response, provider, model                             
    • Confidence scoring                                                      
   
                                                                                
                                                                                
   
                      Local Vault (SQLite)                                    
    • Immediate local backup                                                  
    • Raw conversation storage                                                
    • Temporary buffer before VIVIM sync                                      
   
                                                                                
                                                                                
   
                      VIVIM Sync Service                                      
    • Transforms AITK schema → VIVIM Prisma schema                            
    • Batches writes (10 conversations / 5 seconds)                           
    • Retry with exponential backoff                                          
    • Idempotency key generation                                              
   
                                                                                 

           
            HTTPS POST (JSON)
            Authorization: Bearer <API_KEY>
            Content-Type: application/json
           

                           API GATEWAY LAYER (VIVIM)                             

                                                                                 
   
                      Express.js Server (Bun)                                 
       
      /api/capture/ingest (NEW)                                            
      • Authentication middleware                                           
      • Rate limiting (100 req/min)                                         
      • Zod schema validation                                               
      • Idempotency handling                                                
       
       
      /api/chat/completions (EXISTING + LiteLLM enhanced)                  
      • Unified provider interface                                          
      • Cost-optimized routing                                              
      • Automatic failover                                                  
       
   
                                                                                 

           
           

                        SERVICE LAYER (VIVIM)                                    

                                                                                 
   
    CaptureIngestionService                                                   
    • Normalizes provider data                                                
    • Creates/updates Conversation entities                                   
    • Creates Message entities (parts: JsonB)                                 
    • Updates ProviderStats                                                   
    • Triggers MemoryExtractionJob                                            
   
                                                                                
                                                                                
   
    LiteLLMRouter (NEW)                                                       
    • Routes AI operations to optimal provider                                
    • Cost-based routing for bulk operations                                  
    • Quality-based routing for user-facing chat                              
    • Automatic failover across 3+ providers                                  
   
                                                                                
                                                                                
   
    MemoryExtractionService (Enhanced)                                        
    • Uses LiteLLM to route to cheapest provider                              
    • 90% cost reduction vs OpenAI-only                                       
    • Real-time cost tracking                                                 
   
                                                                                
                                                                                
   
    CostAnalyticsService (NEW)                                                
    • Aggregates daily costs                                                  
    • Provider cost breakdown                                                 
    • Optimization recommendations                                            
   
                                                                                 

           
           

                          DATA LAYER (PostgreSQL)                                

                                                                                 
   
    Prisma ORM                                                                
                                                                              
    Core Tables:                                                              
    • Conversation (captured conversations)                                   
    • Message (individual messages with parts: JsonB)                         
    • Memory (extracted memories with embeddings)                             
    • AiPersona (user AI personas)                                            
    • TopicProfile (topic tracking)                                           
    • EntityProfile (entity tracking)                                         
                                                                              
    LiteLLM Tables (NEW):                                                     
    • provider_costs (pricing from LiteLLM registry)                          
    • usage_logs (per-request cost tracking)                                  
    • cost_analytics (daily aggregated costs)                                 
                                                                              
    AITK Integration Tables:                                                  
    • capture_attempts (audit trail for all captures)                         
    • provider_stats (provider-level metrics)                                 
   
                                                                                 

```

---

## Data Flow Scenarios

### Scenario 1: Real-Time AI Capture

```
1. User opens ChatGPT in browser
         
         
2. AITK MITM proxy intercepts HTTPS POST to api.openai.com
         
         
3. AITrafficClassifier analyzes request structure
   • Detects: messages array, model, max_tokens
   • Confidence: 0.95
   • Provider: OpenAI
         
         
4. Store in AITK Vault (SQLite)
   • Local backup created immediately
         
         
5. VIVIM Sync Service queues for batch sync
         
         
6. Every 5 seconds (or 10 conversations): FLUSH
         
         
7. POST to VIVIM /api/capture/ingest
   {
     "conversations": [...],
     "capturedAt": "2026-03-27T10:30:00Z",
     "source": "aitk",
     "version": "1.0"
   }
         
         
8. VIVIM validates, deduplicates, stores
   • Check contentHash for duplicates
   • Create Conversation + Messages
   • Update ProviderStats
         
         
9. Async MemoryExtractionJob triggered
   • Routed via LiteLLM to Groq (cheapest)
   • Cost: $0.0007 vs $0.03 with OpenAI
         
         
10. User sees conversation in VIVIM UI
    • Within 5-10 seconds of capture
```

### Scenario 2: User Chat via VIVIM (LiteLLM Routing)

```
1. User sends message in VIVIM chat interface
         
         
2. VIVIM Server receives request
   POST /api/chat/completions
   { messages: [...], model: "gpt-4" }
         
         
3. LiteLLMRouter intercepts
   • Task: "conversation-chat"
   • Strategy: Quality-first routing
         
         
4. Check provider availability
   • OpenAI: [OK] (API key configured)
   • Anthropic: [OK]
   • Google: [Error] (no API key)
         
         
5. Route to optimal provider
   • Primary: openai/gpt-4o
   • Fallback chain: [anthropic/claude-3-5-sonnet, google/gemini-1.5-pro]
         
         
6. LiteLLM completion() call
   • Automatic retry on failure
   • Timeout: 30s per provider
   • Max retries: 3
         
         
7. Response received
   • Text: "..."
   • Usage: { prompt_tokens: 100, completion_tokens: 200 }
   • Model: "gpt-4o-2024-05-13"
         
         
8. Log usage to database
   • provider: "openai"
   • model: "gpt-4o"
   • costUSD: 0.0035 (calculated via LiteLLM)
         
         
9. Return to user
   • Response time: ~800ms
   • Cost tracked for analytics
```

### Scenario 3: Memory Extraction (Cost-Optimized)

```
1. MemoryExtractionJob created
   • conversationId: "abc123"
   • status: "pending"
   • priority: 0
         
         
2. MemoryExtractionService picks up job
   • Checks LiteLLMRouter for optimal provider
         
         
3. LiteLLMRouter.getOptimalProvider()
   • Task: "memory-extraction"
   • Budget: $0.001 per 1K tokens
   • Min quality: 0.8
         
         
4. Query provider_costs table
   • ORDER BY input_cost_per_token ASC
   • Filter: available providers only
         
         
5. Select: groq/llama-3-70b-8192
   • Cost: $0.00059/1K input, $0.00079/1K output
   • vs OpenAI gpt-4o: $0.005/1K input, $0.015/1K output
   • Savings: 88%
         
         
6. Execute extraction via LiteLLM
   • Prompt: "Extract key memories from this conversation..."
   • Messages: conversation messages
         
         
7. Parse extracted memories
   • Validate JSON structure
   • Check confidence scores
         
         
8. Store memories in database
   • Create Memory entities
   • Generate embeddings (via Voyage - cheapest)
         
         
9. Update job status
   • status: "completed"
   • extractedMemories: [...]
         
         
10. Log cost to usage_logs
    • Total cost: $0.0012
    • vs OpenAI would be: $0.015
    • Savings: $0.0138 (92%)
```

---

## Component Interaction Matrix

| Component | Communicates With | Protocol | Data Format |
|-----------|------------------|----------|-------------|
| **AITK Proxy** | User browsers/apps | HTTPS | HTTP/1.1 |
| **AITK Classifier** | MITM Proxy | In-process | Python objects |
| **VIVIM Sync Service** | AITK Vault | SQLite | SQL |
| **VIVIM Sync Service** | VIVIM API | HTTPS | JSON |
| **VIVIM Ingest API** | CaptureIngestionService | In-process | JavaScript |
| **CaptureIngestionService** | Prisma ORM | PostgreSQL | SQL |
| **LiteLLMRouter** | LiteLLM | In-process / HTTP | JavaScript / JSON |
| **LiteLLMRouter** | AI Providers | HTTPS | JSON |
| **MemoryExtractionService** | LiteLLMRouter | In-process | JavaScript |
| **CostAnalyticsService** | Prisma ORM | PostgreSQL | SQL |

---

## API Specifications

### AITK → VIVIM Ingestion API

**Endpoint:** `POST /api/capture/ingest`

**Headers:**
```
Authorization: Bearer <VIVIM_API_KEY>
Content-Type: application/json
X-Idempotency-Key: <sha256_hash>
```

**Request Body:**
```json
{
  "conversations": [
    {
      "conversation": {
        "id": "aitk_conv_123",
        "provider": "openai",
        "sourceUrl": "capture://api.openai.com/aitk_conv_123",
        "contentHash": "abc123def456",
        "title": "Debugging Python script",
        "model": "gpt-4o",
        "capturedAt": "2026-03-27T10:30:00Z",
        "metadata": {
          "confidence": 0.95,
          "signals": ["known_domain:OpenAI(+15)", "url_pattern:/v1/chat/completions(+10)"],
          "is_streaming": false
        },
        "tags": ["captured", "aitk", "openai"]
      },
      "messages": [
        {
          "id": "aitk_conv_123-user-0",
          "role": "user",
          "author": "captured",
          "parts": [{"type": "text", "text": "Help me debug this..."}],
          "contentHash": "user_hash_123",
          "messageIndex": 0,
          "metadata": {
            "source": "aitk_capture",
            "original_headers": {...}
          }
        },
        {
          "id": "aitk_conv_123-assistant-1",
          "role": "assistant",
          "author": "openai",
          "parts": [{"type": "text", "text": "Sure, let me help..."}],
          "contentHash": "assistant_hash_456",
          "messageIndex": 1,
          "status": "completed",
          "metadata": {
            "source": "aitk_capture",
            "response_status": 200
          }
        }
      ],
      "captureAttempt": {
        "id": "aitk_conv_123-capture",
        "sourceUrl": "/v1/chat/completions",
        "provider": "openai",
        "status": "success",
        "startedAt": "2026-03-27T10:30:00Z",
        "completedAt": "2026-03-27T10:30:01Z",
        "conversationId": "aitk_conv_123"
      }
    }
  ],
  "capturedAt": "2026-03-27T10:30:00Z",
  "source": "aitk",
  "version": "1.0"
}
```

**Response (Success):**
```json
{
  "success": true,
  "ingested": ["conv_uuid_1", "conv_uuid_2"],
  "skipped": [],
  "errors": [],
  "stats": {
    "total": 2,
    "new": 2,
    "updated": 0
  }
}
```

**Response (Idempotent):**
```json
{
  "success": true,
  "idempotent": true,
  "conversationIds": ["conv_uuid_1"]
}
```

**Response (Error):**
```json
{
  "success": false,
  "error": "Validation failed",
  "details": [
    {
      "path": ["conversations", 0, "conversation", "provider"],
      "message": "Required"
    }
  ]
}
```

---

### LiteLLM Router Internal API

**Method:** `route(options)`

**Options:**
```javascript
{
  task: 'memory-extraction' | 'conversation-chat' | 'semantic-search' | 'summarization',
  messages: Array<{ role: string, content: string }>,
  userId: string,
  conversationId?: string,
  mode?: 'chat' | 'completion' | 'embedding',
  temperature?: number,
  maxTokens?: number,
  stream?: boolean,
}
```

**Returns:**
```javascript
{
  text: string,
  usage: {
    prompt_tokens: number,
    completion_tokens: number,
    total_tokens: number,
  },
  model: string,
  provider: string,
  duration: number, // ms
  finishReason: string,
}
```

**Example Usage:**
```javascript
import { litellmRouter } from './ai/litellm-router.js';

// Memory extraction (cost-optimized)
const extraction = await litellmRouter.route({
  task: 'memory-extraction',
  messages: conversationMessages,
  userId: 'user_123',
  conversationId: 'conv_456',
});

// User-facing chat (quality-optimized)
const chat = await litellmRouter.route({
  task: 'conversation-chat',
  messages: userMessages,
  userId: 'user_123',
  temperature: 0.7,
});
```

---

## Security Architecture

### Authentication Flow

```

                    AITK → VIVIM Authentication                  

                                                                 
  1. AITK generates API key on first setup                       
     aitk config set vivim_api_key <key>                         
                                                                 
  2. VIVIM API validates on each request                         
     • Check API key in database (ApiKeys table)                 
     • Verify not expired                                        
     • Check rate limits                                         
                                                                 
  3. Rate limiting per API key                                   
     • 100 requests/minute                                       
     • 1000 requests/hour                                        
     • 10000 requests/day                                        
                                                                 
  4. Idempotency enforcement                                     
     • X-Idempotency-Key header                                  
     • Store hash of request + response                          
     • Return cached response for duplicate                      
                                                                 

```

### Data Encryption

| Data State | Encryption Method |
|------------|-------------------|
| **In Transit (AITK → VIVIM)** | HTTPS (TLS 1.3) |
| **In Transit (VIVIM → AI Providers)** | HTTPS (TLS 1.3) |
| **At Rest (VIVIM PostgreSQL)** | TDE or pgcrypto |
| **At Rest (AITK SQLite)** | SQLCipher (optional) |
| **API Keys** | Hashed with bcrypt |
| **Provider API Keys** | Encrypted with AES-256-GCM |

### Audit Trail

All operations logged to:
- `capture_attempts` - Every capture attempt
- `usage_logs` - Every AI API call
- `cost_analytics` - Daily cost aggregations
- Application logs (Pino) - All service operations

---

## Performance Considerations

### AITK Capture Performance

| Metric | Target | Notes |
|--------|--------|-------|
| Classification latency | < 50ms | Per request/response |
| Vault write latency | < 10ms | SQLite local |
| Sync flush interval | 5 seconds | Or 10 conversations |
| VIVIM API latency | < 500ms | P95 for ingestion |

### VIVIM Ingestion Performance

| Metric | Target | Notes |
|--------|--------|-------|
| Request validation | < 10ms | Zod schema |
| Deduplication check | < 20ms | Indexed contentHash |
| Conversation create | < 50ms | Bulk insert |
| Memory job trigger | < 10ms | Async queue |

### LiteLLM Routing Performance

| Metric | Target | Notes |
|--------|--------|-------|
| Provider selection | < 5ms | In-memory cache |
| Failover decision | < 100ms | On provider failure |
| Cost calculation | < 10ms | Cached pricing |
| Usage logging | < 20ms | Async write |

---

## Monitoring & Observability

### Key Metrics Dashboard

```

                    VIVIM + AITK + LiteLLM Dashboard             

                                                                 
  CAPTURE METRICS (AITK)                                         
                                            
  • Captures today: 1,247                                        
  • Capture success rate: 98.5%                                  
  • Avg classification confidence: 0.92                          
  • Providers detected: 12                                       
                                                                 
  INGESTION METRICS (VIVIM)                                      
                                            
  • Ingested conversations: 1,238                                
  • Skipped (duplicates): 9                                      
  • Errors: 0                                                    
  • Avg ingestion latency: 234ms                                 
                                                                 
  AI USAGE METRICS (LiteLLM)                                     
                                            
  • Requests today: 3,456                                        
  • Cost today: $12.34                                           
  • Avg cost per request: $0.0036                                
  • Top provider: Groq (45%)                                     
  • Failover events: 3                                           
                                                                 
  MEMORY EXTRACTION                                              
                                            
  • Extractions today: 847                                       
  • Avg cost per extraction: $0.0012                             
  • Savings vs OpenAI: 92%                                       
                                                                 

```

### Alerting Rules

| Alert | Condition | Severity | Action |
|-------|-----------|----------|--------|
| Capture failure rate > 5% | 5min window | Warning | Notify on-call |
| Ingestion latency P95 > 1s | 10min window | Warning | Investigate |
| AI cost > $50/day | Daily threshold | Critical | Review routing |
| Provider unavailable | 2min window | Critical | Failover triggered |
| Memory extraction failing | 10 failures | Warning | Check queue |

---

## Deployment Architecture

### Development

```

                    Local Development Setup                   

                                                              
  AITK Proxy: localhost:8080                                  
  VIVIM Server: localhost:3000                                
  PostgreSQL: localhost:5432                                  
  AITK Vault: ~/.aitk/vault.db                                
                                                              
  Environment variables:                                      
  • VIVIM_API_KEY=dev_key_123                                 
  • OPENAI_API_KEY=sk-...                                     
  • GROQ_API_KEY=gsk_...                                      
                                                              

```

### Production

```

                    Production Architecture                   

                                                              
   
    AITK Proxy (User's machine)                            
    • System-wide proxy (iptables/pf)                      
    • Local SQLite vault                                   
    • Sync to VIVIM cloud                                  
   
                                                             
                           HTTPS                             
                                                             
   
    VIVIM Cloud (AWS/GCP)                                  
      
      Load Balancer                                     
      
                                                          
      
      VIVIM Server Cluster (Bun + Express)              
      • /api/capture/ingest                             
      • /api/chat/completions                           
      • LiteLLM Router                                  
      
                                                          
      
      PostgreSQL (RDS/Cloud SQL)                        
      • Conversations                                   
      • Messages                                        
      • Usage logs                                      
      • Provider costs                                  
      
   
                                                              

```

---

## Testing Strategy

### Test Pyramid

```
                    
                       E2E      10% - Full pipeline tests
                  
                   Integration    30% - Service-to-service tests
                
                     Unit           60% - Component tests
              
```

### Test Coverage Targets

| Component | Coverage Target |
|-----------|-----------------|
| AITK Classifier | 90% |
| VIVIM Sync Service | 85% |
| CaptureIngestionService | 85% |
| LiteLLMRouter | 90% |
| ProviderFailover | 95% |
| CostAnalyticsService | 80% |

### Critical Test Scenarios

1. **AITK captures OpenAI conversation → VIVIM stores correctly**
2. **Duplicate conversation is skipped (idempotency)**
3. **LiteLLM routes to cheapest provider for memory extraction**
4. **Provider failover works when primary is down**
5. **Cost tracking is accurate across all providers**
6. **Rate limiting prevents abuse**
7. **Idempotency prevents duplicate ingestion**

---

## Rollback Procedures

### Scenario 1: AITK Sync Issues

```bash
# 1. Disable sync in AITK
aitk config set vivim_sync.enabled false

# 2. Restart AITK proxy
aitk restart

# 3. Data continues to store locally in vault.db
# 4. Investigate and fix VIVIM API issue
# 5. Re-enable sync when resolved
aitk config set vivim_sync.enabled true
```

### Scenario 2: LiteLLM Routing Issues

```bash
# 1. Set LiteLLM to bypass mode
export LITELLM_BYPASS=true

# 2. All requests use Vercel AI SDK directly
# 3. Investigate LiteLLM issue
# 4. Re-enable when resolved
export LITELLM_BYPASS=false
```

### Scenario 3: Database Migration Issues

```bash
# 1. Rollback migration
bunx prisma migrate resolve --rolled-back add_litellm_support

# 2. Restore from backup
pg_restore -d vivim_db /backups/pre-migration.backup

# 3. Investigate and fix migration
# 4. Re-run when resolved
```

---

## Appendix: Provider Routing Decision Tree

```
                         
                           AI Request     
                         
                                  
                         
                           What task?     
                         
                                  
          
                                                        
                     
      Memory               Conversation           Embedding  
    Extraction               Chat                            
                     
                                                        
                     
    Cost-first            Quality-              Cost-first  
    routing               first                 routing     
                     
                                                        
                     
    Groq/Tog-             OpenAI/               Voyage/     
    ether                 Anthropic             OpenAI      
                     
```

---

**Next Steps:**
1. Review and approve all three design documents
2. Create GitHub issues for each implementation task
3. Begin Phase 1: AITK VIVIM Sync Service + LiteLLM Router
4. Set up monitoring dashboards before deployment
