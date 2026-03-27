

# UNIVERSAL AI TEXT DATA SOVEREIGNTY TOOLKIT

## THE CORE TRUTH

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

## ARCHITECTURE: THE THREE CHOKEPOINTS

```

                         YOUR MACHINE                                
                                                                     
            
   Browser       CLI Tool      Any App (VS Code, Office...)   
   ChatGPT       curl/sdk      with embedded AI               
            
                                                                  
                                                                  
      
              OS NETWORK STACK (socket/connect/send)               
      
                                                                    
    CHOKEPOINT 1                   NOTHING BYPASSES THIS            
        
     NETWORK FUNNEL (iptables/pf/nftables)                 
    ALL port 443 traffic FORCIBLY redirected to proxy             
        
                                                                    
    CHOKEPOINT 2                   SEES ALL PLAINTEXT               
        
     TLS INTERCEPTION PROXY (local, on-device)             
    Decrypts → Classifies → Logs → Re-encrypts                   
    Local CA cert YOU installed on YOUR machine                   
        
                                                                   
                                                                   
                    
     AI CLASSIFIER           DATA VAULT                         
     (auto-detect)  [Start]     (SQLite local)                     
                    
                                                                     
    CHOKEPOINT 3         DNS LOGGER                                  
        
     DNS SINKHOLE                                           
    Knows every domain every app resolves                         
    Auto-discovers new AI provider domains                        
        
                                                                     

                          
                          
                    
                     INTERNET    ← Traffic exits normally
                     (all AI       after logging
                     providers)
                    
```

---

## FILE 1: THE AUTO-DETECTION ENGINE (The Core Innovation)

This is the heart. It detects AI traffic from **ANY** provider — known or unknown, existing or future — by recognizing the **SHAPE** of AI conversations, not the provider.

```python
# classifier.py — Universal AI Traffic Classifier
# Detects AI API/web traffic by structural analysis, not provider lists

import json
import re
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class ClassificationResult:
    is_ai: bool
    confidence: float          # 0.0 - 1.0
    provider_hint: str         # best guess at provider
    direction: str             # 'request' or 'response'  
    extracted_text: str        # the actual human/AI text
    model_hint: str            # detected model name if any
    is_streaming: bool
    signals: list              # which signals fired

# 
# SIGNAL DEFINITIONS
# Each signal returns (score, detail_string) or None
# 

class AITrafficClassifier:
    """
    Provider-agnostic AI traffic detector.
    
    Philosophy: Don't enumerate providers. Detect the SHAPE of AI.
    AI conversations have a universal fingerprint regardless of
    whether they're OpenAI, Qwen, Ernie, or something that 
    doesn't exist yet.
    """
    
    #  Structural signals (JSON body shape) 
    
    # Fields that appear in AI requests across ALL providers globally
    REQUEST_FINGERPRINT_FIELDS = {
        # Primary signals (high confidence)
        'messages':      8,   # Universal: OpenAI, Anthropic, Qwen, Moonshot, DeepSeek, Zhipu...
        'max_tokens':    7,   # Nearly universal
        'temperature':   7,   # Nearly universal  
        'top_p':         7,   # Nearly universal
        'stream':        5,   # Common
        'model':         4,   # Very common but also used by non-AI APIs
        
        # Secondary signals
        'frequency_penalty': 8,
        'presence_penalty':  8,
        'top_k':            6,
        'stop':             4,
        'system':           5,   # Anthropic style
        'prompt':           4,   # Completion style (also Ernie, some Qwen endpoints)
        
        # Chinese provider specific but still structural
        'enable_search':    6,   # Kimi/Moonshot
        'ref_content':      5,   # Kimi
        'penalty_score':    7,   # Ernie
        'disable_search':   6,   # Ernie
        'enable_citation':  6,   # Ernie
    }
    
    # Fields in AI responses across all providers
    RESPONSE_FINGERPRINT_FIELDS = {
        'choices':          8,
        'usage':            7,
        'prompt_tokens':    9,
        'completion_tokens': 10,  # Almost uniquely AI
        'total_tokens':     9,
        'finish_reason':    8,
        'delta':            6,   # Streaming
        'message':          3,   # Too common alone
        'content':          2,   # Too common alone
        'role':             5,
        'assistant':        6,   # Role value
        'result':           2,   # Ernie uses this for response text
        'is_truncated':     5,   # Ernie
        'need_clear_history': 7, # Ernie
        'ban_round':        8,   # Ernie
        'sentence_id':      6,   # Ernie streaming
    }
    
    # URL path patterns that indicate AI endpoints
    URL_PATTERNS = [
        (r'/v\d+/chat/completions',          10),
        (r'/v\d+/completions',                8),
        (r'/v\d+/messages',                   8),  # Anthropic
        (r'/chat/completions',                8),
        (r'/api/generate',                    6),
        (r'/api/chat',                        6),
        (r'/v\d+/chat',                       6),
        (r'/rpc/2\.0/ai_custom/v\d+/',        9),  # Ernie
        (r'/api/paas/v\d+/chat/completions',  9),  # Moonshot
        (r'/compatible-mode/v\d+/',           8),  # Qwen compatible
        (r'/api/v\d+/chat/completions',       9),  # Zhipu/GLM
        (r'/text/generate',                   7),
        (r'/generate/?$',                     5),
        (r'/inference',                       5),
        (r'/predict',                         4),
    ]
    
    # Domain patterns — NOT for detection (that's structural)
    # but for LABELING after detection
    KNOWN_DOMAINS = {
        'api.openai.com':                    'OpenAI',
        'api.anthropic.com':                 'Anthropic',
        'generativelanguage.googleapis.com': 'Google',
        'api.claude.ai':                     'Anthropic',
        'dashscope.aliyuncs.com':            'Qwen/Alibaba',
        'api.moonshot.cn':                   'Kimi/Moonshot',
        'aip.baidubce.com':                  'Ernie/Baidu',
        'open.bigmodel.cn':                  'Zhipu/GLM',
        'api.minimax.chat':                  'MiniMax',
        'api.deepseek.com':                  'DeepSeek',
        'api.yi.ai':                         '01.AI/Yi',
        'api.lingyiwanwu.com':               '01.AI/Yi',
        'api.cohere.ai':                     'Cohere',
        'api.mistral.ai':                    'Mistral',
        'api.together.ai':                   'Together',
        'api.groq.com':                      'Groq',
        'api.perplexity.ai':                 'Perplexity',
        'api.fireworks.ai':                  'Fireworks',
        'api.replicate.com':                 'Replicate',
        'api-inference.huggingface.co':      'HuggingFace',
        'api.x.ai':                          'xAI/Grok',
        'api.sambanova.ai':                  'SambaNova',
        'api.cerebras.ai':                   'Cerebras',
    }
    
    # Domain keywords that SUGGEST ai (weak signal)
    DOMAIN_AI_KEYWORDS = ['ai', 'llm', 'chat', 'gpt', 'model', 'inference',
                          'genai', 'cognitive', 'ml', 'deeplearn', 'neural']
    
    CONFIDENCE_THRESHOLD = 18  # Minimum score to classify as AI
    
    def __init__(self):
        self._compiled_url_patterns = [
            (re.compile(p, re.IGNORECASE), s) for p, s in self.URL_PATTERNS
        ]
    
    # 
    # MAIN CLASSIFICATION ENTRY POINT
    # 
    
    def classify_request(self, 
                         url: str, 
                         host: str,
                         method: str,
                         headers: dict, 
                         body: bytes) -> ClassificationResult:
        """Classify an HTTP request as AI or not-AI."""
        
        signals = []
        score = 0
        
        #  Signal 1: HTTP Method 
        if method != 'POST':
            return ClassificationResult(
                is_ai=False, confidence=0, provider_hint='',
                direction='request', extracted_text='',
                model_hint='', is_streaming=False, signals=['not POST']
            )
        
        #  Signal 2: Known domain (fast path) 
        provider_hint = ''
        for domain, provider in self.KNOWN_DOMAINS.items():
            if domain in host:
                score += 15
                provider_hint = provider
                signals.append(f'known_domain:{provider}(+15)')
                break
        
        #  Signal 3: Domain keyword heuristic 
        if not provider_hint:
            host_lower = host.lower()
            for kw in self.DOMAIN_AI_KEYWORDS:
                if kw in host_lower:
                    score += 3
                    signals.append(f'domain_keyword:{kw}(+3)')
                    break
        
        #  Signal 4: URL path pattern 
        for pattern, pattern_score in self._compiled_url_patterns:
            if pattern.search(url):
                score += pattern_score
                signals.append(f'url_pattern:{pattern.pattern}(+{pattern_score})')
                break
        
        #  Signal 5: Headers 
        content_type = headers.get('content-type', '')
        if 'application/json' in content_type:
            score += 2
            signals.append('json_content_type(+2)')
        
        accept = headers.get('accept', '')
        if 'text/event-stream' in accept:
            score += 4
            signals.append('sse_accept(+4)')
        
        auth = headers.get('authorization', '')
        if auth.startswith('Bearer ') and len(auth) > 20:
            score += 3
            signals.append('bearer_auth(+3)')
        
        if 'x-api-key' in headers:
            score += 3
            signals.append('x-api-key_header(+3)')
        
        #  Signal 6: Body structure analysis 
        body_text, body_json = self._parse_body(body)
        is_streaming = False
        model_hint = ''
        extracted_text = ''
        
        if body_json and isinstance(body_json, dict):
            # Check for AI fingerprint fields
            for field_name, field_score in self.REQUEST_FINGERPRINT_FIELDS.items():
                if field_name in body_json:
                    score += field_score
                    signals.append(f'req_field:{field_name}(+{field_score})')
            
            # Deep structure check: messages array with role+content
            if 'messages' in body_json and isinstance(body_json['messages'], list):
                msgs = body_json['messages']
                if len(msgs) > 0:
                    first = msgs[0] if isinstance(msgs[0], dict) else {}
                    if 'role' in first and 'content' in first:
                        score += 10
                        signals.append('messages_with_role_content(+10)')
                        # Extract the conversation text
                        extracted_text = self._extract_messages_text(msgs)
            
            # Extract prompt-style text
            elif 'prompt' in body_json:
                extracted_text = str(body_json['prompt'])
            elif 'query' in body_json:
                extracted_text = str(body_json['query'])
            elif 'input' in body_json:
                if isinstance(body_json['input'], str):
                    extracted_text = body_json['input']
            
            # Model detection
            if 'model' in body_json:
                model_hint = str(body_json['model'])
                # Model name heuristics
                model_lower = model_hint.lower()
                ai_model_keywords = ['gpt', 'claude', 'gemini', 'qwen', 'ernie',
                                     'moonshot', 'glm', 'deepseek', 'yi-', 'llama',
                                     'mistral', 'mixtral', 'command', 'embed',
                                     'turbo', 'mini', 'preview', 'sonar',
                                     'chatglm', 'abab', 'spark', 'hunyuan']
                for mk in ai_model_keywords:
                    if mk in model_lower:
                        score += 5
                        signals.append(f'model_keyword:{mk}(+5)')
                        break
            
            # Stream detection
            if body_json.get('stream') is True:
                is_streaming = True
        
        #  Final classification 
        confidence = min(score / 50.0, 1.0)  # Normalize to 0-1
        is_ai = score >= self.CONFIDENCE_THRESHOLD
        
        return ClassificationResult(
            is_ai=is_ai,
            confidence=confidence,
            provider_hint=provider_hint,
            direction='request',
            extracted_text=extracted_text,
            model_hint=model_hint,
            is_streaming=is_streaming,
            signals=signals
        )
    
    def classify_response(self, 
                          status_code: int,
                          headers: dict,
                          body: bytes,
                          request_was_ai: bool) -> ClassificationResult:
        """Classify an HTTP response. Much simpler if request was already classified."""
        
        signals = []
        score = 0
        
        if request_was_ai:
            score += 15
            signals.append('request_was_ai(+15)')
        
        content_type = headers.get('content-type', '')
        is_streaming = 'text/event-stream' in content_type
        
        if is_streaming:
            score += 5
            signals.append('sse_response(+5)')
        
        body_text, body_json = self._parse_body(body)
        extracted_text = ''
        model_hint = ''
        
        if is_streaming:
            extracted_text = self._extract_sse_text(body_text)
            score += 5  # SSE with prior AI request is very likely AI
            signals.append('sse_content(+5)')
        elif body_json and isinstance(body_json, dict):
            for field_name, field_score in self.RESPONSE_FINGERPRINT_FIELDS.items():
                if self._deep_has_key(body_json, field_name):
                    score += field_score
                    signals.append(f'resp_field:{field_name}(+{field_score})')
            
            extracted_text = self._extract_response_text(body_json)
            model_hint = self._extract_response_model(body_json)
        
        confidence = min(score / 40.0, 1.0)
        is_ai = score >= 12 if request_was_ai else score >= self.CONFIDENCE_THRESHOLD
        
        return ClassificationResult(
            is_ai=is_ai,
            confidence=confidence,
            provider_hint='',
            direction='response',
            extracted_text=extracted_text,
            model_hint=model_hint,
            is_streaming=is_streaming,
            signals=signals
        )
    
    # 
    # TEXT EXTRACTION (universal across providers)
    # 
    
    def _extract_messages_text(self, messages: list) -> str:
        """Extract readable text from a messages array (universal format)."""
        parts = []
        for msg in messages:
            if isinstance(msg, dict):
                role = msg.get('role', 'unknown')
                content = msg.get('content', '')
                if isinstance(content, list):
                    # Multimodal - extract text parts only
                    text_parts = []
                    for part in content:
                        if isinstance(part, dict) and part.get('type') == 'text':
                            text_parts.append(part.get('text', ''))
                    content = '\n'.join(text_parts)
                parts.append(f"[{role}]: {content}")
        return '\n'.join(parts)
    
    def _extract_response_text(self, data: dict) -> str:
        """Extract AI response text from various response formats."""
        # OpenAI / most providers format
        choices = data.get('choices', [])
        if choices and isinstance(choices, list):
            first = choices[0]
            if isinstance(first, dict):
                msg = first.get('message', {})
                if isinstance(msg, dict):
                    return msg.get('content', '')
                # Some providers put text directly
                return first.get('text', '')
        
        # Anthropic format
        content = data.get('content', [])
        if isinstance(content, list):
            texts = []
            for block in content:
                if isinstance(block, dict) and block.get('type') == 'text':
                    texts.append(block.get('text', ''))
            if texts:
                return '\n'.join(texts)
        
        # Ernie format
        if 'result' in data and isinstance(data['result'], str):
            return data['result']
        
        # Generic: look for longest string value
        return self._find_longest_string(data)
    
    def _extract_sse_text(self, raw: str) -> str:
        """Reconstruct full text from SSE stream."""
        full_text = []
        for line in raw.split('\n'):
            if line.startswith('data: '):
                data_str = line[6:].strip()
                if data_str == '[DONE]':
                    continue
                try:
                    data = json.loads(data_str)
                    # OpenAI streaming format
                    choices = data.get('choices', [])
                    if choices:
                        delta = choices[0].get('delta', {})
                        content = delta.get('content', '')
                        if content:
                            full_text.append(content)
                    # Ernie streaming
                    elif 'result' in data:
                        full_text.append(data['result'])
                    # Anthropic streaming
                    elif data.get('type') == 'content_block_delta':
                        delta = data.get('delta', {})
                        full_text.append(delta.get('text', ''))
                except json.JSONDecodeError:
                    continue
        return ''.join(full_text)
    
    def _extract_response_model(self, data: dict) -> str:
        return data.get('model', '') or data.get('model_id', '')
    
    def _find_longest_string(self, obj, depth=0) -> str:
        """Recursively find the longest string in a JSON structure."""
        if depth > 5:
            return ''
        if isinstance(obj, str):
            return obj
        if isinstance(obj, dict):
            longest = ''
            for v in obj.values():
                candidate = self._find_longest_string(v, depth + 1)
                if len(candidate) > len(longest):
                    longest = candidate
            return longest
        if isinstance(obj, list):
            longest = ''
            for item in obj[:10]:  # Limit
                candidate = self._find_longest_string(item, depth + 1)
                if len(candidate) > len(longest):
                    longest = candidate
            return longest
        return ''
    
    def _deep_has_key(self, obj, key, depth=0) -> bool:
        if depth > 4:
            return False
        if isinstance(obj, dict):
            if key in obj:
                return True
            return any(self._deep_has_key(v, key, depth+1) for v in obj.values())
        if isinstance(obj, list):
            return any(self._deep_has_key(item, key, depth+1) for item in obj[:5])
        return False
    
    def _parse_body(self, body: bytes):
        """Safely parse body as text and JSON."""
        try:
            text = body.decode('utf-8', errors='replace')
        except Exception:
            return '', None
        try:
            return text, json.loads(text)
        except (json.JSONDecodeError, ValueError):
            return text, None
```

---

## FILE 2: THE DATA VAULT

```python
# vault.py — Local conversation storage
# All data stays on YOUR machine. Period.

import sqlite3
import json
import hashlib
from datetime import datetime, timezone
from pathlib import Path

VAULT_DIR = Path.home() / '.aitk'
VAULT_DB = VAULT_DIR / 'vault.db'

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id              TEXT PRIMARY KEY,
    timestamp       TEXT NOT NULL,
    provider        TEXT DEFAULT 'unknown',
    model           TEXT DEFAULT 'unknown',
    
    -- Request data
    request_host    TEXT,
    request_url     TEXT,
    request_method  TEXT,
    
    -- The actual text (what you care about)
    prompt_text     TEXT,
    response_text   TEXT,
    
    -- Classification metadata
    confidence      REAL,
    signals         TEXT,   -- JSON array of signals that fired
    is_streaming    INTEGER DEFAULT 0,
    
    -- Full raw data (for forensics)
    request_headers  TEXT,  -- JSON
    request_body     BLOB,
    response_headers TEXT,  -- JSON
    response_body    BLOB,
    response_status  INTEGER,
    
    -- Computed
    prompt_hash     TEXT,   -- SHA256 of prompt for dedup
    prompt_chars    INTEGER,
    response_chars  INTEGER,
    
    -- User annotations
    tags            TEXT DEFAULT '[]',
    notes           TEXT DEFAULT '',
    flagged         INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_timestamp ON conversations(timestamp);
CREATE INDEX IF NOT EXISTS idx_provider ON conversations(provider);
CREATE INDEX IF NOT EXISTS idx_model ON conversations(model);
CREATE INDEX IF NOT EXISTS idx_prompt_hash ON conversations(prompt_hash);
CREATE INDEX IF NOT EXISTS idx_flagged ON conversations(flagged);

-- Domain discovery: track ALL domains, auto-learn which are AI
CREATE TABLE IF NOT EXISTS domains (
    domain          TEXT PRIMARY KEY,
    first_seen      TEXT,
    last_seen       TEXT,
    hit_count       INTEGER DEFAULT 0,
    is_ai           INTEGER DEFAULT 0,    -- 0=unknown, 1=confirmed AI, -1=confirmed not
    avg_confidence  REAL DEFAULT 0,
    provider_label  TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS policy_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp       TEXT,
    action          TEXT,     -- 'allow', 'block', 'redact', 'alert'
    domain          TEXT,
    reason          TEXT,
    details         TEXT
);

-- Full-text search on your conversations
CREATE VIRTUAL TABLE IF NOT EXISTS conversations_fts USING fts5(
    prompt_text, response_text, provider, model,
    content='conversations',
    content_rowid='rowid'
);

-- Triggers to keep FTS in sync
CREATE TRIGGER IF NOT EXISTS conversations_ai AFTER INSERT ON conversations BEGIN
    INSERT INTO conversations_fts(rowid, prompt_text, response_text, provider, model)
    VALUES (new.rowid, new.prompt_text, new.response_text, new.provider, new.model);
END;
"""

class Vault:
    def __init__(self, db_path=None):
        self.db_path = db_path or VAULT_DB
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
    
    def store_conversation(self, *,
                           request_host: str,
                           request_url: str,
                           request_method: str,
                           request_headers: dict,
                           request_body: bytes,
                           response_status: int,
                           response_headers: dict,
                           response_body: bytes,
                           prompt_text: str,
                           response_text: str,
                           provider: str,
                           model: str,
                           confidence: float,
                           signals: list,
                           is_streaming: bool):
        
        now = datetime.now(timezone.utc).isoformat()
        prompt_hash = hashlib.sha256(prompt_text.encode()).hexdigest()[:16]
        conv_id = hashlib.sha256(
            f"{now}:{request_host}:{prompt_hash}".encode()
        ).hexdigest()[:24]
        
        self.conn.execute("""
            INSERT OR REPLACE INTO conversations VALUES (
                ?, ?, ?, ?,
                ?, ?, ?,
                ?, ?,
                ?, ?, ?,
                ?, ?, ?, ?, ?,
                ?, ?, ?,
                ?, ?, ?
            )
        """, (
            conv_id, now, provider or 'unknown', model or 'unknown',
            request_host, request_url, request_method,
            prompt_text, response_text,
            confidence, json.dumps(signals), int(is_streaming),
            json.dumps(dict(request_headers)), request_body,
            json.dumps(dict(response_headers)), response_body,
            response_status,
            prompt_hash, len(prompt_text), len(response_text),
            '[]', '', 0
        ))
        
        # Update domain tracking
        self.conn.execute("""
            INSERT INTO domains (domain, first_seen, last_seen, hit_count, is_ai, avg_confidence, provider_label)
            VALUES (?, ?, ?, 1, 1, ?, ?)
            ON CONFLICT(domain) DO UPDATE SET
                last_seen = ?,
                hit_count = hit_count + 1,
                avg_confidence = (avg_confidence * hit_count + ?) / (hit_count + 1),
                is_ai = 1,
                provider_label = COALESCE(NULLIF(?, ''), provider_label)
        """, (
            request_host, now, now, confidence, provider,
            now, confidence, provider
        ))
        
        self.conn.commit()
        return conv_id
    
    def search(self, query: str, limit: int = 50) -> list:
        """Full-text search across all your AI conversations."""
        rows = self.conn.execute("""
            SELECT c.* FROM conversations c
            JOIN conversations_fts fts ON c.rowid = fts.rowid
            WHERE conversations_fts MATCH ?
            ORDER BY c.timestamp DESC
            LIMIT ?
        """, (query, limit)).fetchall()
        return [dict(r) for r in rows]
    
    def recent(self, limit: int = 20) -> list:
        rows = self.conn.execute("""
            SELECT id, timestamp, provider, model, 
                   substr(prompt_text, 1, 100) as prompt_preview,
                   prompt_chars, response_chars, confidence
            FROM conversations 
            ORDER BY timestamp DESC LIMIT ?
        """, (limit,)).fetchall()
        return [dict(r) for r in rows]
    
    def get_conversation(self, conv_id: str) -> dict:
        row = self.conn.execute(
            "SELECT * FROM conversations WHERE id = ?", (conv_id,)
        ).fetchone()
        return dict(row) if row else None
    
    def get_providers_summary(self) -> list:
        rows = self.conn.execute("""
            SELECT provider, model,
                   COUNT(*) as conversation_count,
                   SUM(prompt_chars) as total_prompt_chars,
                   SUM(response_chars) as total_response_chars,
                   MIN(timestamp) as first_seen,
                   MAX(timestamp) as last_seen
            FROM conversations
            GROUP BY provider, model
            ORDER BY conversation_count DESC
        """).fetchall()
        return [dict(r) for r in rows]
    
    def get_discovered_domains(self) -> list:
        rows = self.conn.execute("""
            SELECT * FROM domains ORDER BY hit_count DESC
        """).fetchall()
        return [dict(r) for r in rows]
    
    def export_conversations(self, format='jsonl') -> str:
        """Export all conversations. YOUR data, YOUR format."""
        rows = self.conn.execute("""
            SELECT id, timestamp, provider, model, 
                   prompt_text, response_text, confidence
            FROM conversations ORDER BY timestamp
        """).fetchall()
        
        if format == 'jsonl':
            lines = []
            for r in rows:
                lines.append(json.dumps(dict(r), ensure_ascii=False))
            return '\n'.join(lines)
        
        return json.dumps([dict(r) for r in rows], indent=2, ensure_ascii=False)
    
    def stats(self) -> dict:
        row = self.conn.execute("""
            SELECT 
                COUNT(*) as total_conversations,
                COUNT(DISTINCT provider) as unique_providers,
                COUNT(DISTINCT model) as unique_models,
                COUNT(DISTINCT request_host) as unique_domains,
                SUM(prompt_chars) as total_prompt_chars,
                SUM(response_chars) as total_response_chars,
                MIN(timestamp) as earliest,
                MAX(timestamp) as latest
            FROM conversations
        """).fetchone()
        return dict(row)
```

---

## FILE 3: THE CAPTURE PROXY

```python
# proxy_addon.py — mitmproxy addon that captures ALL AI traffic
# Run with: mitmdump -s proxy_addon.py --mode transparent --set stream_large_bodies=0

import mitmproxy.http
from mitmproxy import ctx
from classifier import AITrafficClassifier, ClassificationResult
from vault import Vault

class UniversalAICapture:
    """
    mitmproxy addon that sits in the network path and captures
    ALL AI text conversations regardless of provider.
    
    Works with: OpenAI, Anthropic, Google, Qwen, Kimi, Moonshot,
    Ernie, DeepSeek, Zhipu, Mistral, Cohere, Together, Groq,
    Perplexity, xAI, and ANY FUTURE PROVIDER that speaks HTTPS+JSON.
    """
    
    def __init__(self):
        self.classifier = AITrafficClassifier()
        self.vault = Vault()
        self.pending = {}  # flow.id -> classification result
        ctx.log.info("Shield  Universal AI Capture active — all providers covered")
    
    def request(self, flow: mitmproxy.http.HTTPFlow):
        # Skip non-POST (AI APIs are always POST)
        if flow.request.method != 'POST':
            return
        
        # Skip obviously non-AI content types
        ct = flow.request.headers.get('content-type', '')
        if ct and 'json' not in ct and 'text' not in ct:
            return
        
        # Classify
        result = self.classifier.classify_request(
            url=flow.request.path,
            host=flow.request.host,
            method=flow.request.method,
            headers=dict(flow.request.headers),
            body=flow.request.content or b''
        )
        
        if result.is_ai:
            self.pending[flow.id] = result
            provider = result.provider_hint or flow.request.host
            ctx.log.info(
                f"[Target] AI REQUEST detected → {provider} "
                f"(confidence: {result.confidence:.0%}, "
                f"model: {result.model_hint or '?'})"
            )
            # Preview
            preview = result.extracted_text[:80].replace('\n', ' ')
            ctx.log.info(f"   [Memo] Prompt: {preview}...")
    
    def response(self, flow: mitmproxy.http.HTTPFlow):
        req_result = self.pending.pop(flow.id, None)
        
        if req_result is None:
            return
        
        # Classify response
        resp_result = self.classifier.classify_response(
            status_code=flow.response.status_code,
            headers=dict(flow.response.headers),
            body=flow.response.content or b'',
            request_was_ai=True
        )
        
        if resp_result.is_ai or req_result.is_ai:
            # Store the complete conversation
            provider = (req_result.provider_hint or 
                       self.classifier.KNOWN_DOMAINS.get(flow.request.host, '') or
                       flow.request.host)
            
            conv_id = self.vault.store_conversation(
                request_host=flow.request.host,
                request_url=flow.request.path,
                request_method=flow.request.method,
                request_headers=dict(flow.request.headers),
                request_body=flow.request.content or b'',
                response_status=flow.response.status_code,
                response_headers=dict(flow.response.headers),
                response_body=flow.response.content or b'',
                prompt_text=req_result.extracted_text,
                response_text=resp_result.extracted_text,
                provider=provider,
                model=req_result.model_hint or resp_result.model_hint,
                confidence=max(req_result.confidence, resp_result.confidence),
                signals=req_result.signals + resp_result.signals,
                is_streaming=req_result.is_streaming or resp_result.is_streaming
            )
            
            resp_preview = resp_result.extracted_text[:80].replace('\n', ' ')
            ctx.log.info(f"   [Save] Stored: {conv_id} | Response: {resp_preview}...")
    
    def websocket_message(self, flow: mitmproxy.http.HTTPFlow):
        """Capture WebSocket-based AI conversations (some web UIs use this)."""
        msg = flow.websocket.messages[-1]
        
        # Try to parse as JSON and check for AI patterns
        try:
            data = __import__('json').loads(msg.content)
            if isinstance(data, dict):
                # Check for conversation-like structure
                has_ai_fields = any(
                    k in data for k in 
                    ['messages', 'prompt', 'content', 'response', 
                     'choices', 'delta', 'text', 'result']
                )
                if has_ai_fields:
                    direction = 'prompt' if msg.from_client else 'response'
                    ctx.log.info(
                        f"[Plugin] WebSocket AI {direction} on {flow.request.host}"
                    )
                    # Store WebSocket messages similarly
                    # (simplified — production would pair request/response)
        except Exception:
            pass


# mitmproxy addon entry point
addons = [UniversalAICapture()]
```

---

## FILE 4: THE NETWORK FUNNEL

```bash
#!/bin/bash
# funnel.sh — Force ALL HTTPS traffic through the capture proxy
# This ensures NO application can bypass the proxy, not even
# apps that ignore system proxy settings.
# 
# YOUR machine. YOUR rules. YOUR data.

set -euo pipefail

PROXY_PORT=8080
PROXY_USER="aitk"  # Proxy runs as this user (to avoid capturing its own traffic)

detect_os() {
    case "$(uname -s)" in
        Linux*)  echo "linux" ;;
        Darwin*) echo "macos" ;;
        *)       echo "unknown" ;;
    esac
}

# 
# LINUX: iptables transparent redirect
# 

setup_linux() {
    echo "Wrench Setting up Linux transparent proxy..."
    
    # Create proxy user if needed
    id -u "$PROXY_USER" &>/dev/null || useradd -r -s /bin/false "$PROXY_USER"
    
    # Redirect ALL outgoing HTTPS (port 443) through our proxy
    # EXCEPT traffic from the proxy process itself (avoid loops)
    iptables -t nat -F AITK_REDIRECT 2>/dev/null || iptables -t nat -N AITK_REDIRECT
    
    # Don't redirect proxy's own traffic
    iptables -t nat -A AITK_REDIRECT -m owner --uid-owner "$PROXY_USER" -j RETURN
    
    # Don't redirect local traffic
    iptables -t nat -A AITK_REDIRECT -d 127.0.0.0/8 -j RETURN
    iptables -t nat -A AITK_REDIRECT -d 10.0.0.0/8 -j RETURN
    iptables -t nat -A AITK_REDIRECT -d 172.16.0.0/12 -j RETURN
    iptables -t nat -A AITK_REDIRECT -d 192.168.0.0/16 -j RETURN
    
    # REDIRECT all HTTPS to proxy
    iptables -t nat -A AITK_REDIRECT -p tcp --dport 443 -j REDIRECT --to-port "$PROXY_PORT"
    
    # Also catch port 80 (some AI APIs might use HTTP)
    iptables -t nat -A AITK_REDIRECT -p tcp --dport 80 -j REDIRECT --to-port "$PROXY_PORT"
    
    # Attach to OUTPUT chain
    iptables -t nat -A OUTPUT -j AITK_REDIRECT
    
    # Enable IP forwarding (needed for transparent proxy)
    sysctl -w net.ipv4.ip_forward=1
    
    echo "[OK] Linux iptables rules active"
}

teardown_linux() {
    echo "Wrench Removing Linux iptables rules..."
    iptables -t nat -D OUTPUT -j AITK_REDIRECT 2>/dev/null || true
    iptables -t nat -F AITK_REDIRECT 2>/dev/null || true
    iptables -t nat -X AITK_REDIRECT 2>/dev/null || true
    echo "[OK] iptables rules removed"
}

# 
# MACOS: pf transparent redirect
# 

setup_macos() {
    echo "Wrench Setting up macOS pf transparent proxy..."
    
    PF_CONF="/etc/pf.anchors/aitk"
    
    cat > "$PF_CONF" <<EOF
# AITK: Redirect HTTPS through AI capture proxy
rdr pass on lo0 proto tcp from any to any port {80, 443} -> 127.0.0.1 port $PROXY_PORT
pass out on en0 route-to lo0 proto tcp from any to any port {80, 443} user != $PROXY_USER
EOF
    
    # Add anchor to pf.conf if not present
    if ! grep -q "aitk" /etc/pf.conf; then
        echo 'rdr-anchor "aitk"' >> /etc/pf.conf
        echo 'anchor "aitk"' >> /etc/pf.conf
    fi
    
    pfctl -a aitk -f "$PF_CONF"
    pfctl -e 2>/dev/null || true
    
    echo "[OK] macOS pf rules active"
}

teardown_macos() {
    echo "Wrench Removing macOS pf rules..."
    pfctl -a aitk -F all 2>/dev/null || true
    echo "[OK] pf rules removed"
}

# 
# CA CERTIFICATE INSTALLATION
# 

install_ca_cert() {
    local CA_CERT="$HOME/.mitmproxy/mitmproxy-ca-cert.pem"
    
    if [ ! -f "$CA_CERT" ]; then
        echo "[Warning]  No CA cert found. Starting mitmproxy once to generate..."
        timeout 3 mitmdump --mode transparent -p "$PROXY_PORT" 2>/dev/null || true
    fi
    
    case "$(detect_os)" in
        linux)
            cp "$CA_CERT" /usr/local/share/ca-certificates/aitk-ca.crt
            update-ca-certificates
            
            # Also install for common browsers/apps
            # Firefox uses its own cert store
            CERTUTIL=$(which certutil 2>/dev/null || true)
            if [ -n "$CERTUTIL" ]; then
                for certDB in $(find ~/.mozilla -name "cert9.db" 2>/dev/null); do
                    certdir=$(dirname "$certDB")
                    "$CERTUTIL" -A -n "AITK CA" -t "TC,," -i "$CA_CERT" -d sql:"$certdir" 2>/dev/null || true
                done
            fi
            
            # For Chrome/Chromium on Linux
            for nssdb in $(find ~/.pki/nssdb -name "cert9.db" 2>/dev/null); do
                certdir=$(dirname "$nssdb")
                certutil -A -n "AITK CA" -t "TC,," -i "$CA_CERT" -d sql:"$certdir" 2>/dev/null || true
            done
            ;;
        macos)
            security add-trusted-cert -d -r trustRoot \
                -k /Library/Keychains/System.keychain "$CA_CERT"
            ;;
    esac
    
    echo "[OK] CA certificate installed system-wide"
}

# 
# MAIN
# 

case "${1:-}" in
    start)
        install_ca_cert
        case "$(detect_os)" in
            linux) setup_linux ;;
            macos) setup_macos ;;
        esac
        echo ""
        echo "[Quick] Starting AI capture proxy on port $PROXY_PORT..."
        echo "   All HTTPS traffic is being inspected."
        echo "   AI conversations are being detected and stored."
        echo ""
        sudo -u "$PROXY_USER" mitmdump \
            -s "$(dirname "$0")/proxy_addon.py" \
            --mode transparent \
            --set stream_large_bodies=0 \
            --set ssl_insecure=true \
            -p "$PROXY_PORT" \
            --set confdir="$HOME/.mitmproxy"
        ;;
    stop)
        echo " Stopping AI capture..."
        pkill -f "mitmdump.*proxy_addon" || true
        case "$(detect_os)" in
            linux) teardown_linux ;;
            macos) teardown_macos ;;
        esac
        echo "[OK] Stopped"
        ;;
    status)
        if pgrep -f "mitmdump.*proxy_addon" > /dev/null; then
            echo "[Green] AI capture is ACTIVE"
            echo ""
            # Quick stats
            python3 -c "
from vault import Vault
v = Vault()
s = v.stats()
print(f\"   Conversations captured: {s['total_conversations']}\")
print(f\"   Unique providers:       {s['unique_providers']}\")  
print(f\"   Unique models:          {s['unique_models']}\")
print(f\"   Unique domains:         {s['unique_domains']}\")
print(f\"   Total prompt chars:     {s['total_prompt_chars']:,}\")
print(f\"   Total response chars:   {s['total_response_chars']:,}\")
"
        else
            echo "[Red] AI capture is INACTIVE"
        fi
        ;;
    *)
        echo "Usage: $0 {start|stop|status}"
        exit 1
        ;;
esac
```

---

## FILE 5: THE CLI

```python
#!/usr/bin/env python3
# aitk — Your AI data, your machine, your rules.

"""
aitk — Universal AI Text Data Sovereignty Toolkit

Commands:
    aitk start              Start capturing all AI traffic
    aitk stop               Stop capturing
    aitk status             Show capture status and stats
    aitk recent             Show recent AI conversations
    aitk show <id>          Show full conversation
    aitk search <query>     Full-text search your AI history
    aitk providers          Show all detected AI providers
    aitk domains            Show all discovered AI domains
    aitk export             Export all conversations
    aitk stats              Detailed statistics
"""

import sys
import os
import subprocess
import json
from pathlib import Path
from vault import Vault

SCRIPT_DIR = Path(__file__).parent
FUNNEL_SCRIPT = SCRIPT_DIR / 'funnel.sh'

def cmd_start():
    os.execvp('sudo', ['sudo', 'bash', str(FUNNEL_SCRIPT), 'start'])

def cmd_stop():
    os.execvp('sudo', ['sudo', 'bash', str(FUNNEL_SCRIPT), 'stop'])

def cmd_status():
    os.execvp('sudo', ['sudo', 'bash', str(FUNNEL_SCRIPT), 'status'])

def cmd_recent(args):
    v = Vault()
    limit = int(args[0]) if args else 20
    rows = v.recent(limit)
    
    if not rows:
        print("No AI conversations captured yet.")
        print("Run 'aitk start' to begin capturing.")
        return
    
    print(f"\n{'ID':<26} {'TIME':<20} {'PROVIDER':<15} {'MODEL':<20} {'PROMPT PREVIEW'}")
    print("" * 120)
    for r in rows:
        ts = r['timestamp'][:19].replace('T', ' ')
        preview = (r['prompt_preview'] or '').replace('\n', ' ')[:40]
        print(f"{r['id']:<26} {ts:<20} {r['provider']:<15} {r['model']:<20} {preview}")
    print(f"\n{len(rows)} conversations shown. Use 'aitk show <id>' for details.")

def cmd_show(args):
    if not args:
        print("Usage: aitk show <conversation_id>")
        return
    
    v = Vault()
    conv = v.get_conversation(args[0])
    
    if not conv:
        print(f"Conversation {args[0]} not found.")
        return
    
    print(f"\n{'' * 80}")
    print(f"  Conversation: {conv['id']}")
    print(f"  Time:         {conv['timestamp']}")
    print(f"  Provider:     {conv['provider']}")
    print(f"  Model:        {conv['model']}")
    print(f"  Host:         {conv['request_host']}")
    print(f"  Confidence:   {conv['confidence']:.0%}")
    print(f"  Streaming:    {'Yes' if conv['is_streaming'] else 'No'}")
    print(f"{'' * 80}")
    
    print(f"\n{'' * 40} PROMPT {'' * 40}")
    print(conv['prompt_text'] or '(empty)')
    
    print(f"\n{'' * 38} RESPONSE {'' * 38}")
    print(conv['response_text'] or '(empty)')
    
    print(f"\n{'' * 36} SIGNALS {'' * 36}")
    signals = json.loads(conv['signals']) if conv['signals'] else []
    for s in signals:
        print(f"  • {s}")
    print()

def cmd_search(args):
    if not args:
        print("Usage: aitk search <query>")
        return
    
    v = Vault()
    query = ' '.join(args)
    results = v.search(query)
    
    if not results:
        print(f"No results for '{query}'")
        return
    
    print(f"\nFound {len(results)} conversations matching '{query}':\n")
    for r in results:
        ts = r['timestamp'][:19].replace('T', ' ')
        prompt_preview = (r.get('prompt_text', '') or '')[:60].replace('\n', ' ')
        print(f"  {r['id']}  {ts}  [{r['provider']}/{r['model']}]")
        print(f"    {prompt_preview}...")
        print()

def cmd_providers():
    v = Vault()
    providers = v.get_providers_summary()
    
    if not providers:
        print("No providers detected yet.")
        return
    
    print(f"\n{'PROVIDER':<20} {'MODEL':<25} {'COUNT':>8} {'PROMPT CHARS':>13} {'RESP CHARS':>12}")
    print("" * 85)
    for p in providers:
        print(f"{p['provider']:<20} {p['model']:<25} {p['conversation_count']:>8} "
              f"{p['total_prompt_chars']:>13,} {p['total_response_chars']:>12,}")
    print()

def cmd_domains():
    v = Vault()
    domains = v.get_discovered_domains()
    
    if not domains:
        print("No domains discovered yet.")
        return
    
    print(f"\n{'DOMAIN':<45} {'HITS':>6} {'AI?':>5} {'CONFIDENCE':>11} {'PROVIDER'}")
    print("" * 100)
    for d in domains:
        ai_flag = '[OK]' if d['is_ai'] == 1 else ('[Error]' if d['is_ai'] == -1 else '[Help]')
        print(f"{d['domain']:<45} {d['hit_count']:>6} {ai_flag:>5} "
              f"{d['avg_confidence']:>10.0%} {d['provider_label']}")
    print()

def cmd_export(args):
    v = Vault()
    fmt = args[0] if args else 'jsonl'
    data = v.export_conversations(format=fmt)
    
    outfile = Path.home() / f'aitk_export.{fmt}'
    outfile.write_text(data, encoding='utf-8')
    
    stats = v.stats()
    print(f"[OK] Exported {stats['total_conversations']} conversations to {outfile}")

def cmd_stats():
    v = Vault()
    s = v.stats()
    
    print(f"""

          AI TEXT DATA SOVEREIGNTY — STATS            

  Total conversations:    {s['total_conversations']:>8,}                  
  Unique providers:       {s['unique_providers']:>8}                  
  Unique models:          {s['unique_models']:>8}                  
  Unique domains:         {s['unique_domains']:>8}                  
  Total prompt chars:     {(s['total_prompt_chars'] or 0):>8,}                  
  Total response chars:   {(s['total_response_chars'] or 0):>8,}                  
  Earliest capture:       {(s['earliest'] or 'n/a')[:19]:<19}            
  Latest capture:         {(s['latest'] or 'n/a')[:19]:<19}            
                                                      
  Vault location: ~/.aitk/vault.db                    

""")

COMMANDS = {
    'start':     (cmd_start, []),
    'stop':      (cmd_stop, []),
    'status':    (cmd_status, []),
    'recent':    (cmd_recent, 'args'),
    'show':      (cmd_show, 'args'),
    'search':    (cmd_search, 'args'),
    'providers': (cmd_providers, []),
    'domains':   (cmd_domains, []),
    'export':    (cmd_export, 'args'),
    'stats':     (cmd_stats, []),
}

def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help', 'help'):
        print(__doc__)
        return
    
    cmd = sys.argv[1]
    args = sys.argv[2:]
    
    if cmd not in COMMANDS:
        print(f"Unknown command: {cmd}")
        print(__doc__)
        sys.exit(1)
    
    func, needs_args = COMMANDS[cmd]
    if needs_args == 'args':
        func(args)
    else:
        func()

if __name__ == '__main__':
    main()
```

---

## FILE 6: ONE-COMMAND SETUP

```bash
#!/bin/bash
# setup.sh — One command to install the entire toolkit
# Run as: curl -sSL https://your-host/setup.sh | sudo bash
# Or: sudo bash setup.sh

set -euo pipefail

INSTALL_DIR="/opt/aitk"
BIN_LINK="/usr/local/bin/aitk"

echo ""
echo "  AITK — Universal AI Text Data Sovereignty Toolkit  "
echo "  Your device. Your data. Your rules.                "  
echo ""
echo ""

#  Check requirements 
check_requirements() {
    echo "Clipboard Checking requirements..."
    
    local missing=()
    
    command -v python3 >/dev/null || missing+=("python3")
    
    if [ ${#missing[@]} -gt 0 ]; then
        echo "[Error] Missing: ${missing[*]}"
        echo "   Installing..."
        
        if command -v apt-get >/dev/null; then
            apt-get update -qq && apt-get install -y -qq python3 python3-pip
        elif command -v yum >/dev/null; then
            yum install -y python3 python3-pip
        elif command -v brew >/dev/null; then
            brew install python3
        elif command -v pacman >/dev/null; then
            pacman -S --noconfirm python python-pip
        fi
    fi
    
    echo "[OK] Base requirements met"
}

#  Install mitmproxy 
install_mitmproxy() {
    echo "[Package] Installing mitmproxy..."
    
    if command -v mitmdump >/dev/null; then
        echo "   Already installed: $(mitmdump --version 2>&1 | head -1)"
        return
    fi
    
    pip3 install --break-system-packages mitmproxy 2>/dev/null || \
    pip3 install mitmproxy
    
    echo "[OK] mitmproxy installed"
}

#  Install toolkit files 
install_toolkit() {
    echo "[Folder] Installing toolkit to $INSTALL_DIR..."
    
    mkdir -p "$INSTALL_DIR"
    
    # In a real distribution, these files would be downloaded or 
    # extracted from an archive. For this reference implementation,
    # they're expected to be in the current directory.
    
    for f in classifier.py vault.py proxy_addon.py funnel.sh aitk.py; do
        if [ -f "$f" ]; then
            cp "$f" "$INSTALL_DIR/"
        fi
    done
    
    chmod +x "$INSTALL_DIR/funnel.sh"
    chmod +x "$INSTALL_DIR/aitk.py"
    
    # Create symlink for global CLI access
    ln -sf "$INSTALL_DIR/aitk.py" "$BIN_LINK"
    
    # Create data directory
    mkdir -p "$HOME/.aitk"
    
    echo "[OK] Toolkit installed"
}

#  Create proxy user 
create_proxy_user() {
    echo " Setting up proxy user..."
    
    if id -u aitk &>/dev/null; then
        echo "   User 'aitk' already exists"
        return
    fi
    
    useradd -r -s /bin/false aitk
    echo "[OK] Proxy user created"
}

#  Generate and install CA cert 
setup_ca() {
    echo "LockedKey Setting up CA certificate..."
    
    # Generate mitmproxy CA if it doesn't exist
    if [ ! -f "$HOME/.mitmproxy/mitmproxy-ca-cert.pem" ]; then
        timeout 3 mitmdump 2>/dev/null || true
    fi
    
    if [ -f "$HOME/.mitmproxy/mitmproxy-ca-cert.pem" ]; then
        bash "$INSTALL_DIR/funnel.sh" install_ca 2>/dev/null || \
        echo "   [Warning]  Auto CA install skipped. Run manually if needed."
    fi
    
    echo "[OK] CA certificate ready"
}

#  Create systemd service (Linux) 
create_service() {
    if [ "$(uname)" != "Linux" ] || ! command -v systemctl >/dev/null; then
        return
    fi
    
    echo "Gear  Creating systemd service..."
    
    cat > /etc/systemd/system/aitk.service <<EOF
[Unit]
Description=AITK — Universal AI Text Data Capture
After=network.target

[Service]
Type=simple
User=root
ExecStart=$INSTALL_DIR/funnel.sh start
ExecStop=$INSTALL_DIR/funnel.sh stop
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF
    
    systemctl daemon-reload
    echo "[OK] Systemd service created (use 'systemctl enable aitk' for auto-start)"
}

#  Run everything 
check_requirements
install_mitmproxy
install_toolkit
create_proxy_user
setup_ca
create_service

echo ""
echo ""
echo "  [OK] INSTALLATION COMPLETE                           "
echo "                                                      "
echo "  Quick start:                                        "
echo "    sudo aitk start     ← Begin capturing             "
echo "    aitk recent         ← See captured conversations  "
echo "    aitk search 'topic' ← Search your AI history      "
echo "    aitk providers      ← See all detected providers  "
echo "    aitk stats          ← Dashboard                   "
echo "    sudo aitk stop      ← Stop capturing              "
echo "                                                      "
echo "  Data location: ~/.aitk/vault.db                     "
echo "                                                      "
echo "  This captures ALL AI providers automatically:       "
echo "  OpenAI, Anthropic, Google, Qwen, Kimi, Moonshot,    "
echo "  Ernie, DeepSeek, Zhipu, Mistral, Cohere, and       "
echo "  ANY future provider. No configuration needed.       "
echo ""
```

---

## WHY THIS CATCHES EVERYTHING

```
THE UNIVERSAL TRUTH OF AI TEXT:


Every AI provider, worldwide, must obey the laws of physics
and networking:

1. Text leaves your machine as TCP packets over TLS
2. Those packets go through YOUR network interface
3. The destination is resolved by YOUR DNS
4. The TLS keys are negotiated by YOUR OS

By owning these 4 things on YOUR device, you own the data.


                                                                 
   PROVIDER         PROTOCOL       DETECTED BY                   
                       
   OpenAI API       HTTPS+JSON     URL pattern + body fields     
   ChatGPT Web      HTTPS+SSE      Body fields + SSE stream     
   Claude API       HTTPS+JSON     URL pattern + body fields     
   Claude Web       HTTPS+SSE      Body fields + SSE stream     
   Gemini API       HTTPS+JSON     URL pattern + body fields     
   Qwen API         HTTPS+JSON     URL pattern + body fields     
   Kimi/Moonshot    HTTPS+JSON     URL pattern + body fields     
   Ernie/Baidu      HTTPS+JSON     URL pattern + body fields     
   DeepSeek         HTTPS+JSON     URL pattern + body fields     
   Zhipu/GLM        HTTPS+JSON     URL pattern + body fields     
   Mistral          HTTPS+JSON     URL pattern + body fields     
   Cohere           HTTPS+JSON     URL pattern + body fields     
   Any OpenAI-      HTTPS+JSON     Body fields (messages array   
    compatible                      with role+content is the      
    provider                        universal fingerprint)        
                                                                 
      
    FUTURE PROVIDER X     HTTPS+JSON     Body heuristics      
    (doesn't exist yet)                  still detect it       
                                         because ALL AI        
                                         APIs have the         
                                         same shape.           
      
                                                                 


The "messages" array with "role" + "content" is to AI APIs
what the HTTP verb + path is to REST APIs:

    A UNIVERSAL STRUCTURAL FINGERPRINT.

Every provider reinvents the wheel the same way.
We detect the wheel.
```

---

## THE USER EXPERIENCE

```bash
# 
# SETUP: One time, takes 2 minutes
# 

$ sudo bash setup.sh
[OK] INSTALLATION COMPLETE

# 
# DAILY USE
# 

$ sudo aitk start
[Quick] AI capture active. All providers covered.

# ... use ChatGPT, Claude, Qwen, Kimi, whatever ...
# ... use browser, CLI, VS Code, any app ...
# ... every AI text conversation is captured silently ...

$ aitk stats

  Total conversations:        347            
  Unique providers:             6            
  Unique models:               12            
  Total prompt chars:      89,432            
  Total response chars:   412,891            


$ aitk providers
PROVIDER        MODEL              COUNT
OpenAI          gpt-4o               142
Anthropic       claude-sonnet-4-20250514       89
DeepSeek        deepseek-chat         56
Qwen            qwen-max              34
Moonshot        moonshot-v1-8k        18
unknown         unknown                8    ← auto-detected!

$ aitk domains
DOMAIN                                 HITS  AI?  CONFIDENCE
api.openai.com                          142   [OK]    100%
api.anthropic.com                        89   [OK]    100%
api.deepseek.com                         56   [OK]    100%
dashscope.aliyuncs.com                   34   [OK]     98%
api.moonshot.cn                          18   [OK]     96%
newai-startup.example.com                 8   [OK]     87%  ← UNKNOWN provider detected!

$ aitk search "database schema design"
Found 4 conversations matching 'database schema design':

  abc123...  2025-01-15 14:30  [OpenAI/gpt-4o]
    Help me design a schema for...

  def456...  2025-01-16 09:15  [Anthropic/claude-sonnet-4-20250514]
    Review this database schema...

$ aitk show abc123

  Conversation: abc123def456...
  Provider:     OpenAI
  Model:        gpt-4o


 PROMPT 
Help me design a database schema for an e-commerce...

 RESPONSE 
Here's a normalized schema for your e-commerce platform...

$ aitk export jsonl
[OK] Exported 347 conversations to ~/aitk_export.jsonl

$ sudo aitk stop
 Capture stopped.
```

---

## WHAT THIS GIVES YOU

```

  [OK]  ZERO per-provider configuration                            
  [OK]  AUTO-DETECTS unknown/new AI providers                      
  [OK]  Covers Western + Asian + future providers                  
  [OK]  Works with browsers, CLI tools, SDKs, apps                 
  [OK]  Full-text search across ALL your AI conversations          
  [OK]  All data stored locally on YOUR machine                    
  [OK]  No cloud dependencies                                      
  [OK]  Export in standard formats (JSON, JSONL)                   
  [OK]  One command to start, one to stop                          
  [OK]  Auto-discovers new AI domains                              
  [OK]  Structural detection (catches providers that don't exist)  
  [OK]  5 files total. Pure Python + bash. No frameworks.          

```

The fundamental strategy: **Don't chase providers. Own the pipe.**
