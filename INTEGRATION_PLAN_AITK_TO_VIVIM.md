# AITK → VIVIM Data Capture Integration Plan

**Document Version:** 1.0  
**Created:** 2026-03-27  
**Status:** Design Phase  

---

## Executive Summary

This document outlines the integration architecture between **AITK (AI Text Data Sovereignty Toolkit)** and **VIVIM Platform**. The integration enables:

1. **Universal AI traffic capture** from any provider (100+ supported via LiteLLM)
2. **Structured data routing** to VIVIM's Conversation/Memory database
3. **Real-time synchronization** between capture layer and application layer
4. **Provider-agnostic ingestion** with automatic normalization

---

## Architecture Overview

```

                         CAPTURE LAYER (AITK Enhanced)                       

                                                                             
         
     Browser/App                       LiteLLM Provider Sync            
     ChatGPT/Claude [Start]  • 100+ provider base_urls                    
     Any AI App            • Auto-discovery of new providers            
         • Dynamic classifier domain updates          
                            
                                                                             
    
                MITM Proxy (mitmproxy + AITK Capture)                     
        
      UniversalAICaptureAddon                                            
      • Intercepts HTTPS traffic (port 443)                             
      • AITrafficClassifier (structural AI detection)                   
      • WebUIClassifier (ChatGPT/Claude web interface capture)          
      • Text extraction (prompts + responses)                           
        
    
                                                                             
                                                                             
    
                Local Data Vault (SQLite)                                 
    • Raw conversation storage                                            
    • Provider/model metadata                                             
    • Classification signals                                              
    • Temporary buffer before VIVIM sync                                  
    
                                                                             
                                                                             
    
                VIVIM Sync Service (NEW)                                  
    • Transforms AITK schema → VIVIM Prisma schema                        
    • Handles deduplication (contentHash-based)                           
    • Batches writes for performance                                      
    • Retry logic with exponential backoff                                
    
                                                                             

                                    
                                     HTTPS POST (JSON)
                                    

                         VIVIM PLATFORM                                      

                                                                             
    
                VIVIM Server (Bun + Express)                              
        
      /api/capture/ingest (NEW ENDPOINT)                                
      • Authentication (API key or JWT)                                 
      • Schema validation (Zod)                                         
      • Rate limiting                                                   
      • Idempotency key support                                         
        
                                                                          
                                                                          
        
      CaptureIngestionService (NEW)                                     
      • Normalizes provider data                                        
      • Creates/updates Conversation                                    
      • Creates Messages with parts (JsonB)                             
      • Triggers MemoryExtractionJob                                    
      • Updates ProviderStats                                           
        
                                                                          
                                                                          
        
      Prisma ORM → PostgreSQL                                           
      • conversations table                                             
      • messages table                                                  
      • memories table (async extraction)                               
      • provider_stats table                                            
        
    
                                                                             

```

---

## Data Flow

### 1. Capture Flow (Real-Time)

```
User interacts with AI (ChatGPT, Claude, etc.)
         
         
AITK MITM Proxy intercepts HTTPS traffic
         
         
Classifier detects AI traffic (structural analysis)
         
         
Extract: prompt_text, response_text, provider, model
         
         
Store in AITK Vault (SQLite) - immediate local backup
         
         
VIVIM Sync Service transforms and batches
         
         
POST to VIVIM /api/capture/ingest
         
         
VIVIM validates, deduplicates, stores in PostgreSQL
         
         
Async MemoryExtractionJob triggered
         
         
User sees conversation in VIVIM UI within seconds
```

### 2. Schema Transformation

**AITK Vault Schema (SQLite):**
```sql
CREATE TABLE conversations (
    id              TEXT PRIMARY KEY,
    timestamp       TEXT,
    provider        TEXT,
    model           TEXT,
    request_host    TEXT,
    request_url     TEXT,
    prompt_text     TEXT,
    response_text   TEXT,
    confidence      REAL,
    signals         TEXT,  -- JSON array
    is_streaming    INTEGER,
    request_headers TEXT,  -- JSON
    request_body    BLOB,
    response_status INTEGER,
    response_headers TEXT,  -- JSON
    response_body   BLOB,
    prompt_hash     TEXT,
    prompt_chars    INTEGER,
    response_chars  INTEGER
);
```

**VIVIM Schema (PostgreSQL via Prisma):**
```prisma
model Conversation {
  id                   String    @id @default(uuid())
  provider             String
  sourceUrl            String    @unique
  contentHash          String?
  title                String
  model                String?
  state                String    @default("ACTIVE")
  createdAt            DateTime  @db.Timestamptz(6)
  updatedAt            DateTime  @db.Timestamptz(6)
  capturedAt           DateTime  @default(now()) @db.Timestamptz(6)
  messageCount         Int       @default(0)
  userMessageCount     Int       @default(0)
  aiMessageCount       Int       @default(0)
  totalTokens          Int?
  metadata             Json      @default("{}")
  tags                 String[]
  ownerId              String?
  messages             Message[]
  captureAttempts      CaptureAttempt[]
  
  @@index([provider])
  @@index([capturedAt(sort: Desc)])
  @@map("conversations")
}

model Message {
  id             String   @id @default(uuid())
  conversationId String
  role           String
  author         String?
  parts          Json     @db.JsonB
  contentHash    String?
  createdAt      DateTime @db.Timestamptz(6)
  messageIndex   Int
  status         String   @default("completed")
  tokenCount     Int?
  metadata       Json     @default("{}")
  conversation   Conversation @relation(fields: [conversationId], references: [id], onDelete: Cascade)
  
  @@index([conversationId, messageIndex])
  @@map("messages")
}
```

---

## Component Specifications

### 1. AITK VIVIM Sync Service (NEW)

**File:** `src/aitk/sync/vivim-sync.js`

```javascript
/**
 * VIVIM Sync Service
 * Transforms AITK vault data → VIVIM schema and syncs
 */
class VIVIMSyncService {
  constructor(config) {
    this.vivimApiUrl = config.vivimApiUrl || 'http://localhost:3000';
    this.apiKey = config.apiKey;
    this.batchSize = config.batchSize || 10;
    this.flushInterval = config.flushInterval || 5000; // 5 seconds
    this.queue = [];
    this.flushTimer = null;
  }

  /**
   * Queue conversation for sync
   */
  async queueConversation(vaultData) {
    const transformed = this.transformToVIVIM(vaultData);
    this.queue.push(transformed);

    if (this.queue.length >= this.batchSize) {
      await this.flush();
    } else if (!this.flushTimer) {
      this.flushTimer = setTimeout(() => this.flush(), this.flushInterval);
    }
  }

  /**
   * Transform AITK vault record → VIVIM format
   */
  transformToVIVIM(vaultData) {
    // Parse AITK signals to extract metadata
    const signals = JSON.parse(vaultData.signals || '[]');
    
    // Generate content hash for deduplication
    const contentHash = this.generateContentHash(
      vaultData.prompt_text,
      vaultData.response_text
    );

    // Extract provider from signals or default to host
    const provider = this.extractProviderFromSignals(signals) || 
                     this.extractProviderFromHost(vaultData.request_host);

    // Generate title from first 50 chars of prompt
    const title = vaultData.prompt_text?.slice(0, 50).replace(/\n/g, ' ') || 'Untitled';

    return {
      // Conversation-level data
      conversation: {
        id: vaultData.id,
        provider,
        sourceUrl: `capture://${vaultData.request_host}/${vaultData.id}`,
        contentHash,
        title,
        model: vaultData.model_hint || 'unknown',
        capturedAt: vaultData.timestamp,
        metadata: {
          confidence: vaultData.confidence,
          signals: signals,
          is_streaming: vaultData.is_streaming,
          request_url: vaultData.request_url,
          request_host: vaultData.request_host,
        },
        tags: this.generateTags(provider, signals),
      },

      // Messages (split prompt + response)
      messages: [
        {
          id: `${vaultData.id}-user-0`,
          role: 'user',
          author: 'captured',
          parts: [
            { type: 'text', text: vaultData.prompt_text }
          ],
          contentHash: this.generateHash(vaultData.prompt_text),
          messageIndex: 0,
          metadata: {
            source: 'aitk_capture',
            original_headers: JSON.parse(vaultData.request_headers || '{}'),
          },
        },
        {
          id: `${vaultData.id}-assistant-1`,
          role: 'assistant',
          author: provider,
          parts: [
            { type: 'text', text: vaultData.response_text }
          ],
          contentHash: this.generateHash(vaultData.response_text),
          messageIndex: 1,
          status: 'completed',
          metadata: {
            source: 'aitk_capture',
            original_headers: JSON.parse(vaultData.response_headers || '{}'),
            response_status: vaultData.response_status,
          },
        },
      ],

      // Capture attempt record
      captureAttempt: {
        id: `${vaultData.id}-capture`,
        sourceUrl: vaultData.request_url,
        provider,
        status: 'success',
        startedAt: vaultData.timestamp,
        completedAt: new Date().toISOString(),
        conversationId: vaultData.id,
      },
    };
  }

  /**
   * Flush queue to VIVIM API
   */
  async flush() {
    if (this.queue.length === 0) return;

    const batch = [...this.queue];
    this.queue = [];
    clearTimeout(this.flushTimer);
    this.flushTimer = null;

    try {
      const response = await fetch(`${this.vivimApiUrl}/api/capture/ingest`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${this.apiKey}`,
          'X-Idempotency-Key': this.generateIdempotencyKey(batch),
        },
        body: JSON.stringify({
          conversations: batch,
          capturedAt: new Date().toISOString(),
          source: 'aitk',
          version: '1.0',
        }),
      });

      if (!response.ok) {
        throw new Error(`VIVIM API error: ${response.status} ${response.statusText}`);
      }

      const result = await response.json();
      console.log(`Synced ${batch.length} conversations to VIVIM`, result);

    } catch (error) {
      console.error('VIVIM sync failed:', error);
      // Re-queue for retry
      this.queue.unshift(...batch);
    }
  }

  generateContentHash(prompt, response) {
    const crypto = require('crypto');
    return crypto
      .createHash('sha256')
      .update(`${prompt}|||${response}`)
      .digest('hex')
      .slice(0, 32);
  }

  generateHash(text) {
    const crypto = require('crypto');
    return crypto
      .createHash('sha256')
      .update(text)
      .digest('hex')
      .slice(0, 32);
  }

  extractProviderFromSignals(signals) {
    for (const signal of signals) {
      if (signal.startsWith('known_domain:')) {
        return signal.split(':')[1].split('(')[0];
      }
    }
    return null;
  }

  extractProviderFromHost(host) {
    const providerMap = {
      'api.openai.com': 'openai',
      'api.anthropic.com': 'anthropic',
      'generativelanguage.googleapis.com': 'google',
      'api.groq.com': 'groq',
      'api.perplexity.ai': 'perplexity',
      'api.together.ai': 'together',
      'api.fireworks.ai': 'fireworks',
      'dashscope.aliyuncs.com': 'qwen',
      'api.moonshot.cn': 'moonshot',
      'aip.baidubce.com': 'ernie',
      'open.bigmodel.cn': 'zhipu',
      'api.deepseek.com': 'deepseek',
    };
    
    for (const [domain, provider] of Object.entries(providerMap)) {
      if (host.includes(domain)) return provider;
    }
    return 'unknown';
  }

  generateTags(provider, signals) {
    const tags = ['captured', 'aitk'];
    
    // Add provider tag
    if (provider && provider !== 'unknown') {
      tags.push(provider);
    }
    
    // Add streaming tag if applicable
    if (signals.some(s => s.includes('sse'))) {
      tags.push('streaming');
    }
    
    // Add high-confidence tag
    const confidenceSignal = signals.find(s => s.includes('confidence'));
    if (confidenceSignal) {
      const confidence = parseFloat(confidenceSignal.match(/[\d.]+/)?.[0] || 0);
      if (confidence > 0.9) tags.push('high-confidence');
    }
    
    return tags;
  }

  generateIdempotencyKey(batch) {
    const hashes = batch.map(b => b.conversation.contentHash).join('|');
    return this.generateHash(hashes);
  }
}

module.exports = { VIVIMSyncService };
```

---

### 2. VIVIM Capture Ingestion API (NEW)

**File:** `src/routes/capture-ingest.js`

```javascript
// VIVIM Server - Capture Ingestion Route
import { Router } from 'express';
import { z } from 'zod';
import { prisma } from '../lib/prisma.js';
import { logger } from '../lib/logger.js';
import { CaptureIngestionService } from '../services/capture-ingestion-service.js';
import { authMiddleware } from '../middleware/auth.js';
import { rateLimiter } from '../middleware/rate-limiter.js';

const router = Router();
const ingestionService = new CaptureIngestionService(prisma);

// Validation schema
const IngestRequestSchema = z.object({
  conversations: z.array(z.object({
    conversation: z.object({
      id: z.string(),
      provider: z.string(),
      sourceUrl: z.string().url(),
      contentHash: z.string().optional(),
      title: z.string(),
      model: z.string().optional(),
      capturedAt: z.string().datetime(),
      metadata: z.record(z.any()).optional(),
      tags: z.array(z.string()).optional(),
    }),
    messages: z.array(z.object({
      id: z.string(),
      role: z.string(),
      author: z.string().optional(),
      parts: z.array(z.object({
        type: z.string(),
        text: z.string(),
      })).optional(),
      contentHash: z.string().optional(),
      messageIndex: z.number().int(),
      status: z.string().optional(),
      metadata: z.record(z.any()).optional(),
    })),
    captureAttempt: z.object({
      id: z.string(),
      sourceUrl: z.string(),
      provider: z.string().optional(),
      status: z.string(),
      startedAt: z.string().datetime(),
      completedAt: z.string().datetime().optional(),
      conversationId: z.string().optional(),
    }).optional(),
  })),
  capturedAt: z.string().datetime(),
  source: z.string(),
  version: z.string(),
});

// Middleware
router.use('/ingest', authMiddleware);
router.use('/ingest', rateLimiter({ max: 100, windowMs: 60000 })); // 100 req/min

/**
 * POST /api/capture/ingest
 * Ingest captured AI conversations from AITK or other capture sources
 */
router.post('/ingest', async (req, res) => {
  const requestId = crypto.randomUUID();
  const log = logger.child({ 
    module: 'capture-ingest', 
    requestId,
    userId: req.user.id,
  });

  log.info('Received capture ingestion request');

  try {
    // Validate request
    const validatedData = IngestRequestSchema.parse(req.body);
    
    // Check idempotency
    const idempotencyKey = req.headers['x-idempotency-key'];
    if (idempotencyKey) {
      const existing = await prisma.captureAttempt.findUnique({
        where: { id: idempotencyKey },
      });
      
      if (existing && existing.status === 'success') {
        log.info('Idempotent request - returning cached result');
        return res.json({ 
          success: true, 
          idempotent: true,
          conversationIds: existing.conversationId ? [existing.conversationId] : [],
        });
      }
    }

    // Process ingestion
    const result = await ingestionService.ingest({
      userId: req.user.id,
      conversations: validatedData.conversations,
      capturedAt: new Date(validatedData.capturedAt),
      source: validatedData.source,
      version: validatedData.version,
    });

    log.info(
      { 
        ingested: result.ingested.length,
        skipped: result.skipped.length,
        errors: result.errors.length,
      },
      'Capture ingestion completed'
    );

    res.json({
      success: true,
      ingested: result.ingested.map(c => c.id),
      skipped: result.skipped.map(s => ({ id: s.id, reason: s.reason })),
      errors: result.errors.map(e => ({ id: e.id, error: e.error })),
      stats: {
        total: result.ingested.length + result.skipped.length + result.errors.length,
        new: result.ingested.filter(c => c.isNew).length,
        updated: result.ingested.filter(c => !c.isNew).length,
      },
    });

  } catch (error) {
    if (error instanceof z.ZodError) {
      log.warn({ errors: error.errors }, 'Validation failed');
      return res.status(400).json({
        success: false,
        error: 'Validation failed',
        details: error.errors,
      });
    }

    log.error({ error: error.message, stack: error.stack }, 'Ingestion failed');
    res.status(500).json({
      success: false,
      error: 'Ingestion failed',
      message: error.message,
    });
  }
});

export default router;
```

---

### 3. VIVIM Capture Ingestion Service (NEW)

**File:** `src/services/capture-ingestion-service.js`

```javascript
import { logger } from '../lib/logger.js';
import { MemoryExtractionJobStatus } from '../types/memory.js';

export class CaptureIngestionService {
  constructor(prisma) {
    this.prisma = prisma;
    this.log = logger.child({ module: 'CaptureIngestionService' });
  }

  /**
   * Ingest captured conversations
   */
  async ingest({ userId, conversations, capturedAt, source, version }) {
    const result = {
      ingested: [],
      skipped: [],
      errors: [],
    };

    // Process in parallel with concurrency limit
    const concurrency = 5;
    for (let i = 0; i < conversations.length; i += concurrency) {
      const batch = conversations.slice(i, i + concurrency);
      const promises = batch.map(conv => 
        this.processConversation(userId, conv, capturedAt, source, version)
          .catch(error => ({ id: conv.conversation.id, error: error.message }))
      );
      
      const batchResults = await Promise.all(promises);
      
      for (const res of batchResults) {
        if (res.error) {
          result.errors.push(res);
        } else if (res.skipped) {
          result.skipped.push(res);
        } else {
          result.ingested.push(res);
        }
      }
    }

    return result;
  }

  /**
   * Process single conversation
   */
  async processConversation(userId, conv, capturedAt, source, version) {
    const { conversation, messages, captureAttempt } = conv;
    
    try {
      // Check for duplicate (by contentHash or sourceUrl)
      const existing = await this.prisma.conversation.findFirst({
        where: {
          OR: [
            { sourceUrl: conversation.sourceUrl },
            { contentHash: conversation.contentHash },
          ],
        },
        include: { messages: true },
      });

      if (existing) {
        // Update existing if newer
        if (new Date(capturedAt) > new Date(existing.capturedAt)) {
          await this.updateExistingConversation(existing, conversation, messages);
          return { id: existing.id, isNew: false };
        }
        
        return { id: existing.id, skipped: true, reason: 'older_duplicate' };
      }

      // Create new conversation
      const newConversation = await this.prisma.conversation.create({
        data: {
          id: conversation.id,
          provider: conversation.provider,
          sourceUrl: conversation.sourceUrl,
          contentHash: conversation.contentHash,
          title: conversation.title,
          model: conversation.model,
          state: 'ACTIVE',
          visibility: 'private',
          createdAt: new Date(conversation.capturedAt),
          updatedAt: new Date(),
          capturedAt: new Date(conversation.capturedAt),
          messageCount: messages.length,
          userMessageCount: messages.filter(m => m.role === 'user').length,
          aiMessageCount: messages.filter(m => m.role === 'assistant').length,
          totalWords: this.countWords(messages),
          totalCharacters: this.countCharacters(messages),
          metadata: conversation.metadata || {},
          tags: conversation.tags || [],
          ownerId: userId,
        },
      });

      // Create messages
      await this.prisma.message.createMany({
        data: messages.map(msg => ({
          id: msg.id,
          conversationId: newConversation.id,
          role: msg.role,
          author: msg.author,
          parts: msg.parts || [{ type: 'text', text: '' }],
          contentHash: msg.contentHash,
          messageIndex: msg.messageIndex,
          status: msg.status || 'completed',
          metadata: msg.metadata || {},
          createdAt: new Date(capturedAt),
        })),
      });

      // Create capture attempt record
      if (captureAttempt) {
        await this.prisma.captureAttempt.create({
          data: {
            id: captureAttempt.id,
            sourceUrl: captureAttempt.sourceUrl,
            provider: captureAttempt.provider,
            status: captureAttempt.status,
            startedAt: new Date(captureAttempt.startedAt),
            completedAt: captureAttempt.completedAt ? new Date(captureAttempt.completedAt) : null,
            conversationId: newConversation.id,
          },
        });
      }

      // Update provider stats
      await this.updateProviderStats(conversation.provider);

      // Trigger memory extraction job
      await this.prisma.memoryExtractionJob.create({
        data: {
          userId,
          conversationId: newConversation.id,
          status: 'pending',
          priority: 0,
          messageRange: { from: 0, to: messages.length - 1 },
        },
      });

      this.log.info(
        { conversationId: newConversation.id, provider: conversation.provider },
        'Conversation ingested'
      );

      return { id: newConversation.id, isNew: true };

    } catch (error) {
      this.log.error(
        { conversationId: conversation.id, error: error.message },
        'Conversation processing failed'
      );
      throw error;
    }
  }

  /**
   * Update existing conversation with new messages
   */
  async updateExistingConversation(existing, conversation, newMessages) {
    // Add new messages that don't exist
    const existingMessageIds = new Set(existing.messages.map(m => m.id));
    const messagesToAdd = newMessages.filter(m => !existingMessageIds.has(m.id));

    if (messagesToAdd.length > 0) {
      await this.prisma.message.createMany({
        data: messagesToAdd.map(msg => ({
          id: msg.id,
          conversationId: existing.id,
          role: msg.role,
          author: msg.author,
          parts: msg.parts || [{ type: 'text', text: '' }],
          contentHash: msg.contentHash,
          messageIndex: msg.messageIndex,
          status: msg.status || 'completed',
          metadata: msg.metadata || {},
          createdAt: new Date(),
        })),
      });

      // Update conversation counts
      await this.prisma.conversation.update({
        where: { id: existing.id },
        data: {
          messageCount: { increment: messagesToAdd.length },
          userMessageCount: { 
            increment: messagesToAdd.filter(m => m.role === 'user').length 
          },
          aiMessageCount: { 
            increment: messagesToAdd.filter(m => m.role === 'assistant').length 
          },
          updatedAt: new Date(),
        },
      });
    }
  }

  /**
   * Update provider statistics
   */
  async updateProviderStats(provider) {
    await this.prisma.providerStats.upsert({
      where: { provider },
      update: {
        totalCaptures: { increment: 1 },
        successfulCaptures: { increment: 1 },
        lastCaptureAt: new Date(),
      },
      create: {
        provider,
        totalCaptures: 1,
        successfulCaptures: 1,
        failedCaptures: 0,
      },
    });
  }

  countWords(messages) {
    return messages.reduce((total, msg) => {
      const text = msg.parts?.map(p => p.text).join(' ') || '';
      return total + (text.match(/\b\w+\b/g)?.length || 0);
    }, 0);
  }

  countCharacters(messages) {
    return messages.reduce((total, msg) => {
      const text = msg.parts?.map(p => p.text).join('') || '';
      return total + text.length;
    }, 0);
  }
}
```

---

## Configuration

### AITK Configuration Update

**File:** `~/.aitk/config.yaml`

```yaml
# AITK Configuration with VIVIM Sync

capture:
  mode: proxy
  proxy:
    port: 8080
    host: "127.0.0.1"

# VIVIM Sync Configuration (NEW)
vivim_sync:
  enabled: true
  api_url: "http://localhost:3000"
  api_key: "${VIVIM_API_KEY}"  # Environment variable
  batch_size: 10
  flush_interval_ms: 5000
  retry:
    max_attempts: 3
    backoff_multiplier: 2
    initial_delay_ms: 1000

detection:
  confidence_threshold: 0.6

storage:
  database_path: "~/.aitk/vault.db"
  retention:
    max_age_days: 30  # Auto-cleanup after sync to VIVIM
```

### VIVIM Environment Variables

**File:** `.env`

```bash
# Capture Ingestion
CAPTURE_INGESTION_ENABLED=true
CAPTURE_INGESTION_RATE_LIMIT=100
CAPTURE_INGESTION_MAX_BATCH_SIZE=50

# AITK Integration
AITK_API_KEY=aitk_live_xxxxxxxxxxxxxxxxxxxx
AITK_WEBHOOK_SECRET=whsec_xxxxxxxxxxxxxxxxxxxx
```

---

## Security Considerations

### 1. Authentication

- **AITK → VIVIM:** API key authentication (Bearer token)
- **Rate limiting:** 100 requests/minute per API key
- **Idempotency:** X-Idempotency-Key header prevents duplicates

### 2. Data Validation

- **Zod schema validation** on all ingestion endpoints
- **Content hash verification** for deduplication
- **Provider whitelist** to prevent injection

### 3. Encryption

- **In transit:** HTTPS required for all API calls
- **At rest:** PostgreSQL TDE or application-level encryption
- **API keys:** Hashed before storage (bcrypt)

### 4. Audit Trail

- All capture attempts logged to `capture_attempts` table
- User ID tracked on all conversations
- Original headers preserved in metadata

---

## Testing Plan

### Unit Tests

```javascript
// tests/unit/vivim-sync.test.js
import { VIVIMSyncService } from '../../src/aitk/sync/vivim-sync.js';

describe('VIVIMSyncService', () => {
  test('transformToVIVIM converts AITK schema correctly', () => {
    const service = new VIVIMSyncService({ apiKey: 'test' });
    const vaultData = { /* ... */ };
    const result = service.transformToVIVIM(vaultData);
    
    expect(result.conversation.provider).toBe('openai');
    expect(result.messages).toHaveLength(2);
    expect(result.conversation.contentHash).toBeDefined();
  });

  test('extractProviderFromSignals parses known_domain signal', () => {
    const service = new VIVIMSyncService({ apiKey: 'test' });
    const signals = ['known_domain:OpenAI(+15)', 'url_pattern:/v1/chat/completions(+10)'];
    
    expect(service.extractProviderFromSignals(signals)).toBe('OpenAI');
  });
});
```

### Integration Tests

```javascript
// tests/integration/capture-ingest.test.js
import request from 'supertest';
import { app } from '../../src/server.js';
import { prisma } from '../../src/lib/prisma.js';

describe('POST /api/capture/ingest', () => {
  beforeEach(async () => {
    await prisma.conversation.deleteMany();
    await prisma.message.deleteMany();
  });

  test('successfully ingests captured conversation', async () => {
    const response = await request(app)
      .post('/api/capture/ingest')
      .set('Authorization', 'Bearer test-api-key')
      .send({
        conversations: [/* ... */],
        capturedAt: new Date().toISOString(),
        source: 'aitk',
        version: '1.0',
      });

    expect(response.status).toBe(200);
    expect(response.body.success).toBe(true);
    expect(response.body.ingested).toHaveLength(1);
  });

  test('rejects duplicate conversation (idempotency)', async () => {
    // First ingestion
    await request(app)
      .post('/api/capture/ingest')
      .set('Authorization', 'Bearer test-api-key')
      .set('X-Idempotency-Key', 'test-key-123')
      .send({ /* ... */ });

    // Second ingestion with same key
    const response = await request(app)
      .post('/api/capture/ingest')
      .set('Authorization', 'Bearer test-api-key')
      .set('X-Idempotency-Key', 'test-key-123')
      .send({ /* ... */ });

    expect(response.body.idempotent).toBe(true);
  });
});
```

---

## Deployment Checklist

### AITK Side

- [ ] Install VIVIM sync service (`npm install` or copy module)
- [ ] Configure `~/.aitk/config.yaml` with VIVIM settings
- [ ] Set `VIVIM_API_KEY` environment variable
- [ ] Test connectivity to VIVIM API
- [ ] Enable sync in AITK (`vivim_sync.enabled: true`)
- [ ] Verify local vault retention policy

### VIVIM Side

- [ ] Run database migration (`bunx prisma migrate deploy`)
- [ ] Add `/api/capture/ingest` route to server
- [ ] Configure rate limiting
- [ ] Generate AITK API key
- [ ] Set up monitoring/alerting for ingestion failures
- [ ] Configure memory extraction worker

### Monitoring

- [ ] Set up alerts for ingestion failure rate > 5%
- [ ] Monitor queue depth in AITK sync service
- [ ] Track average ingestion latency
- [ ] Log provider distribution for capacity planning

---

## Rollback Plan

If issues occur:

1. **Disable sync in AITK:**
   ```bash
   aitk config set vivim_sync.enabled false
   ```

2. **Pause ingestion in VIVIM:**
   ```bash
   # Set maintenance mode
   bun run src/scripts/set-maintenance-mode.js --enable
   ```

3. **Revert database schema (if needed):**
   ```bash
   bunx prisma migrate resolve --rolled-back <migration_name>
   ```

4. **Restore from backup:**
   ```bash
   # AITK vault is SQLite - restore from backup
   cp ~/.aitk/vault.db.backup ~/.aitk/vault.db
   
   # VIVIM PostgreSQL - use pg_restore
   pg_restore -d vivim_db /backups/vivim_backup.sql
   ```

---

## Appendix A: Provider Mapping Table

| AITK Provider | VIVIM Provider | Notes |
|---------------|----------------|-------|
| OpenAI | openai | Direct mapping |
| Anthropic | anthropic | Direct mapping |
| Google | google | Maps to Vertex AI or AI Studio |
| Groq | groq | Direct mapping |
| Together | together_ai | LiteLLM naming convention |
| Fireworks | fireworks_ai | LiteLLM naming convention |
| Qwen/Alibaba | qwen | Via Dashscope |
| Moonshot/Kimi | moonshot | Direct mapping |
| Ernie/Baidu | ernie | Via Baidu AI Cloud |
| Zhipu/GLM | zhipu | Direct mapping |
| DeepSeek | deepseek | Direct mapping |
| xAI/Grok | xai | Direct mapping |
| Mistral | mistral | Direct mapping |
| Cohere | cohere | Direct mapping |
| Perplexity | perplexity | Direct mapping |
| Cerebras | cerebras | Via LiteLLM |
| SambaNova | sambanova | Via LiteLLM |

---

## Appendix B: Signal Type Mapping

| AITK Signal | VIVIM Metadata Field |
|-------------|---------------------|
| `known_domain:OpenAI(+15)` | `metadata.provider_confidence` |
| `url_pattern:/v1/chat/completions(+10)` | `metadata.endpoint_type` |
| `req_field:messages(+8)` | `metadata.request_format` |
| `resp_field:choices(+8)` | `metadata.response_format` |
| `sse_accept(+4)` | `metadata.streaming_request` |
| `sse_response(+5)` | `metadata.streaming_response` |
| `model_keyword:gpt(+5)` | `metadata.model_family` |

---

**Next Steps:**
1. Review and approve this design document
2. Create implementation tasks in project tracker
3. Begin Phase 1: AITK VIVIM Sync Service development
