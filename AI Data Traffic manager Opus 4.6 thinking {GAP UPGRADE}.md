

# AITK v3 — COMPLETE GAP ANALYSIS, PATCHES & DIAGNOSTIC ENGINE

## PART 1: SYSTEMATIC GAP ANALYSIS

```
I reviewed every file, every code path, every assumption.
Here is EVERYTHING that is wrong, missing, or fragile.

Organized by severity: CRITICAL → HIGH → MEDIUM → LOW
```

### CRITICAL GAPS

```
GAP-C1: BROWSER WEB UI TRAFFIC IS NOT API TRAFFIC

  PROBLEM:
    When user asks "when was my last chatgpt.com message" they mean
    the ChatGPT WEB INTERFACE — not the API.
    
    chatgpt.com uses:
      - POST to https://chatgpt.com/backend-api/conversation
      - WebSocket via wss://chatgpt.com/...
      - Custom headers (authorization via cookies, not Bearer tokens)
      - Request body is NOT the standard messages array
      
    Same problem for:
      - claude.ai → uses its own web API format
      - chat.deepseek.com → custom web format
      - kimi.moonshot.cn → custom web format
      - yiyan.baidu.com (Ernie web) → custom format
      - tongyi.aliyun.com (Qwen web) → custom format
      - chatglm.cn (Zhipu web) → custom format
      
    Our classifier only detects API-format traffic.
    Web UI traffic has DIFFERENT body structures.
    
  IMPACT: TOTAL MISS of all web browser AI conversations.
  
  
GAP-C2: mitmproxy STREAMING HANDLER SIGNATURE WRONG

  PROBLEM:
    In proxy_addon.py, the stream handler is:
      flow.response.stream = self._create_stream_handler(flow.id)
    
    But mitmproxy's stream interface expects a callable that takes
    (chunks) where chunks is a generator. The actual API is:
      flow.response.stream = lambda chunks: chunks  (passthrough)
    OR you must use the responseheaders hook differently.
    
    The current implementation will CRASH on streaming responses.
    
  IMPACT: ALL streaming AI responses fail to capture.
  

GAP-C3: VAULT SCHEMA MISMATCH — INSERT HAS WRONG COLUMN COUNT

  PROBLEM:
    Schema defines 23 columns but INSERT uses 23 placeholders.
    However the column 'response_status' is listed after response_body
    in schema but the INSERT order puts response_headers, response_body,
    response_status sequentially. Need to verify exact alignment.
    
    More critically: the FTS trigger references 'rowid' but SQLite
    WITHOUT ROWID tables don't have rowid. Our table uses
    TEXT PRIMARY KEY which means rowid is implicit but FTS
    content sync requires explicit rowid mapping.
    
  IMPACT: FTS search silently broken. Data inserts may fail.


GAP-C4: TRANSPARENT PROXY NEEDS SPECIFIC MITMPROXY MODE

  PROBLEM:
    iptables REDIRECT changes the destination to 127.0.0.1:PROXY_PORT.
    mitmproxy in --mode transparent needs to know the ORIGINAL 
    destination. On Linux this works via SO_ORIGINAL_DST.
    
    BUT: This requires mitmproxy to run as root OR have 
    CAP_NET_ADMIN. Running as user 'aitk' without this capability
    means mitmproxy can't determine where traffic was going.
    
  IMPACT: All transparent proxy connections fail.
```

### HIGH GAPS

```
GAP-H1: CERTIFICATE PINNING IN OFFICIAL APPS

  PROBLEM:
    Official mobile/desktop apps often pin certificates:
    - OpenAI's official app
    - Claude's desktop app  
    - Cursor IDE (uses Claude/OpenAI under the hood)
    These reject our CA even if system-trusted.
    
  MITIGATION: Can't fully solve, but can detect and report.


GAP-H2: NO DEDUPLICATION OF STREAMING CHUNKS

  PROBLEM:
    If a streaming response is retried or if mitmproxy delivers
    the response both via streaming hooks AND the final response
    body, we could store duplicates.
    

GAP-H3: PYTHON certifi PATCHING IS FRAGILE

  PROBLEM:
    Appending to certifi's cacert.pem gets overwritten when
    certifi is upgraded via pip. User runs pip install --upgrade
    certifi and our CA cert disappears.
    

GAP-H4: NODE_TLS_REJECT_UNAUTHORIZED=0 IS TOO BROAD

  PROBLEM:
    Setting NODE_TLS_REJECT_UNAUTHORIZED=0 globally disables
    ALL TLS verification for ALL Node.js apps. This is a 
    security concern beyond our proxy.
    
  FIX: Use NODE_EXTRA_CA_CERTS instead (already set).
       Remove the NODE_TLS_REJECT_UNAUTHORIZED=0 line.


GAP-H5: VAULT DB LOCKING UNDER HIGH THROUGHPUT

  PROBLEM:
    SQLite default is journal_mode=DELETE with no WAL.
    If proxy writes and CLI reads simultaneously, we get
    SQLITE_BUSY errors.
    

GAP-H6: NO HANDLING OF GZIP/BROTLI/ZSTD COMPRESSED BODIES

  PROBLEM:
    Many AI APIs return compressed responses. 
    mitmproxy usually decompresses automatically, but if 
    content-encoding is set and mitmproxy doesn't handle it,
    our classifier sees binary garbage.
    

GAP-H7: WEB UI AUTH IS COOKIE-BASED, NOT BEARER TOKEN

  PROBLEM:
    Our classifier gives +3 score for Bearer auth header.
    But web UIs (chatgpt.com, claude.ai) use cookies.
    This means web UI traffic scores LOWER and may miss
    the confidence threshold.
```

### MEDIUM GAPS

```
GAP-M1: grpc TRAFFIC NOT HANDLED
  Some AI providers (Google's Vertex AI) use gRPC which is
  HTTP/2 with protobuf bodies, not JSON. Our classifier
  can't parse protobuf.

GAP-M2: MULTIPART FORM DATA
  Some endpoints accept multipart/form-data with text fields.
  Our classifier only checks application/json.

GAP-M3: CONVERSATION PAIRING FOR WEBSOCKETS
  WebSocket messages are stored individually, not paired
  as request/response conversations.

GAP-M4: HISTORY FILE PERMISSIONS
  readline history file may contain sensitive command history.
  Should be 0600.

GAP-M5: PROXY USER UID DETECTION
  If 'aitk' user already exists with different UID, the
  iptables owner match may use wrong UID.

GAP-M6: THE CLI TOOL ITSELF MAKES AI API CALLS
  When the chat agent uses GenericHTTPBackend, those API calls
  go through the proxy too, creating recursive capture.
  Our tool's own AI queries get captured as conversations.

GAP-M7: NO CONVERSATION SESSION GROUPING
  Multiple messages in the same ChatGPT conversation are stored
  as separate entries with no session linking.
```

---

## PART 2: ALL PATCHES

```python
# patches.py — All fixes in one file
# Apply these to the existing codebase

"""
PATCH INDEX:
  PATCH-C1:  Web UI classifier (chatgpt.com, claude.ai, etc.)
  PATCH-C2:  Fix mitmproxy streaming handler
  PATCH-C3:  Fix vault schema and FTS
  PATCH-C4:  Fix transparent proxy capabilities
  PATCH-H3:  Persistent CA cert injection for pip upgrades
  PATCH-H4:  Remove NODE_TLS_REJECT_UNAUTHORIZED
  PATCH-H5:  WAL mode for SQLite
  PATCH-H6:  Ensure body decompression
  PATCH-H7:  Web UI auth detection
  PATCH-M6:  Exclude self-traffic from capture
"""
```

### PATCH-C1: Web UI Classifier

```python
# classifier_webui.py — Detects AI web interface traffic
# This catches chatgpt.com, claude.ai, and ALL web-based AI UIs

"""
Web UI AI traffic has completely different structure than API traffic.
This classifier handles the web conversation format.

Key insight: Web UIs send conversation history to backend APIs
that are DIFFERENT from the public developer APIs, but they still
contain the user's text in recognizable structures.
"""

import json
import re
from dataclasses import dataclass
from typing import Optional, Tuple

@dataclass  
class WebUIMatch:
    is_ai: bool
    provider: str
    prompt_text: str
    response_text: str
    confidence: float
    conversation_id: str
    signals: list


class WebUIClassifier:
    """
    Detects and extracts text from AI web interface traffic.
    
    Unlike the API classifier which looks for messages arrays,
    this looks for the specific backend API patterns used by
    each major AI web interface.
    
    ALSO includes a GENERIC web UI detector for unknown sites.
    """
    
    #  Known web UI patterns 
    # Each entry: (host_pattern, path_pattern, extractor_function_name)
    WEB_UI_PATTERNS = [
        # ChatGPT
        {
            'hosts': ['chatgpt.com', 'chat.openai.com'],
            'paths': [
                r'/backend-api/conversation$',
                r'/backend-api/lat/r$',
            ],
            'extractor': '_extract_chatgpt',
            'provider': 'ChatGPT-Web',
        },
        # Claude
        {
            'hosts': ['claude.ai'],
            'paths': [
                r'/api/organizations/.+/chat_conversations/.+/completion$',
                r'/api/append_message',
                r'/api/complete',
            ],
            'extractor': '_extract_claude_web',
            'provider': 'Claude-Web',
        },
        # Gemini
        {
            'hosts': ['gemini.google.com'],
            'paths': [
                r'/_/BardChatUi/data/assistant.lamda.BardFrontendService/StreamGenerate',
                r'/app/_/ml',
            ],
            'extractor': '_extract_gemini_web',
            'provider': 'Gemini-Web',
        },
        # DeepSeek
        {
            'hosts': ['chat.deepseek.com'],
            'paths': [
                r'/api/v0/chat/completion',
                r'/api/v0/chat/create_chat',
            ],
            'extractor': '_extract_deepseek_web',
            'provider': 'DeepSeek-Web',
        },
        # Kimi (Moonshot)
        {
            'hosts': ['kimi.moonshot.cn'],
            'paths': [
                r'/api/chat/.+/completion/stream',
                r'/api/chat$',
            ],
            'extractor': '_extract_kimi_web',
            'provider': 'Kimi-Web',
        },
        # Baidu Ernie ()
        {
            'hosts': ['yiyan.baidu.com', 'chat.baidu.com'],
            'paths': [
                r'/eb/chat/completion',
                r'/eb/chat/new',
            ],
            'extractor': '_extract_ernie_web',
            'provider': 'Ernie-Web',
        },
        # Qwen ()
        {
            'hosts': ['tongyi.aliyun.com', 'qianwen.aliyun.com'],
            'paths': [
                r'/dialog/conversation',
                r'/api/chat/send',
            ],
            'extractor': '_extract_qwen_web',
            'provider': 'Qwen-Web',
        },
        # ChatGLM ()
        {
            'hosts': ['chatglm.cn'],
            'paths': [
                r'/chatglm/backend-api/assistant/stream',
                r'/chatglm/backend-api/v1/stream',
            ],
            'extractor': '_extract_chatglm_web',
            'provider': 'ChatGLM-Web',
        },
        # Perplexity
        {
            'hosts': ['www.perplexity.ai', 'perplexity.ai'],
            'paths': [
                r'/socket.io/',   # Uses Socket.IO
            ],
            'extractor': '_extract_perplexity_web',
            'provider': 'Perplexity-Web',
        },
        # Poe (aggregator)
        {
            'hosts': ['poe.com'],
            'paths': [
                r'/api/gql_POST',
                r'/api/send_message',
            ],
            'extractor': '_extract_poe_web',
            'provider': 'Poe-Web',
        },
        # Grok
        {
            'hosts': ['grok.x.ai', 'x.com'],
            'paths': [
                r'/i/api/2/grok/add_response',
            ],
            'extractor': '_extract_generic_web',
            'provider': 'Grok-Web',
        },
    ]
    
    def __init__(self):
        # Compile patterns
        for pattern in self.WEB_UI_PATTERNS:
            pattern['_host_set'] = set(pattern['hosts'])
            pattern['_path_compiled'] = [
                re.compile(p, re.IGNORECASE) for p in pattern['paths']
            ]
    
    def classify(self, host: str, path: str, method: str,
                 headers: dict, body: bytes) -> Optional[WebUIMatch]:
        """Check if this request is from a known AI web UI."""
        
        if method not in ('POST', 'PUT', 'PATCH'):
            return None
        
        # Clean host
        host_clean = host.lower().split(':')[0]
        
        #  Check known patterns 
        for pattern in self.WEB_UI_PATTERNS:
            if host_clean not in pattern['_host_set']:
                continue
            
            for compiled_path in pattern['_path_compiled']:
                if compiled_path.search(path):
                    # Matched! Extract text
                    extractor = getattr(self, pattern['extractor'], self._extract_generic_web)
                    prompt_text, conv_id = extractor(body, headers)
                    
                    if prompt_text:
                        return WebUIMatch(
                            is_ai=True,
                            provider=pattern['provider'],
                            prompt_text=prompt_text,
                            response_text='',  # Filled on response
                            confidence=0.95,
                            conversation_id=conv_id,
                            signals=[f"webui_match:{pattern['provider']}"]
                        )
        
        #  Generic detection for UNKNOWN web UIs 
        return self._detect_generic_webui(host_clean, path, headers, body)
    
    def classify_response(self, host: str, headers: dict, 
                          body: bytes, is_streaming: bool) -> str:
        """Extract response text from web UI response."""
        
        host_clean = host.lower().split(':')[0]
        
        if is_streaming:
            return self._extract_webui_stream(body, host_clean)
        
        return self._extract_webui_response_body(body, host_clean)
    
    #  Specific extractors 
    
    def _extract_chatgpt(self, body: bytes, headers: dict) -> Tuple[str, str]:
        """ChatGPT web uses a specific JSON structure."""
        try:
            data = json.loads(body)
            
            # ChatGPT sends messages in a nested structure
            messages = data.get('messages', [])
            if messages:
                texts = []
                for msg in messages:
                    if isinstance(msg, dict):
                        content = msg.get('content', {})
                        if isinstance(content, dict):
                            parts = content.get('parts', [])
                            for part in parts:
                                if isinstance(part, str):
                                    texts.append(part)
                        elif isinstance(content, str):
                            texts.append(content)
                
                conv_id = data.get('conversation_id', '') or data.get('parent_message_id', '')
                return '\n'.join(texts), conv_id
            
            # Alternative: prompt field
            prompt = data.get('prompt', '')
            if prompt:
                return prompt, data.get('conversation_id', '')
            
            # Action-based messages
            action = data.get('action', '')
            if action in ('next', 'continue', 'variant'):
                # Dig through the message structure
                for msg in data.get('messages', []):
                    if isinstance(msg, dict):
                        author = msg.get('author', {})
                        if isinstance(author, dict) and author.get('role') == 'user':
                            content = msg.get('content', {})
                            if isinstance(content, dict):
                                parts = content.get('parts', [])
                                return '\n'.join(str(p) for p in parts if isinstance(p, str)), ''
            
        except (json.JSONDecodeError, Exception):
            pass
        
        return self._fallback_text_extract(body), ''
    
    def _extract_claude_web(self, body: bytes, headers: dict) -> Tuple[str, str]:
        """Claude web uses organization-scoped API."""
        try:
            data = json.loads(body)
            
            prompt = data.get('prompt', '')
            if prompt:
                return prompt, data.get('conversation_uuid', '')
            
            # Attachments with text
            attachments = data.get('attachments', [])
            texts = []
            if prompt:
                texts.append(prompt)
            for att in attachments:
                if isinstance(att, dict):
                    extracted = att.get('extracted_content', '')
                    if extracted:
                        texts.append(f"[attachment]: {extracted}")
            
            return '\n'.join(texts) if texts else '', data.get('conversation_uuid', '')
            
        except Exception:
            pass
        return self._fallback_text_extract(body), ''
    
    def _extract_deepseek_web(self, body: bytes, headers: dict) -> Tuple[str, str]:
        try:
            data = json.loads(body)
            prompt = data.get('prompt', '') or data.get('message', '')
            conv_id = data.get('chat_session_id', '') or data.get('chat_id', '')
            
            if not prompt:
                messages = data.get('messages', [])
                if messages:
                    last = messages[-1]
                    if isinstance(last, dict):
                        prompt = last.get('content', '')
            
            return prompt, conv_id
        except Exception:
            pass
        return self._fallback_text_extract(body), ''
    
    def _extract_kimi_web(self, body: bytes, headers: dict) -> Tuple[str, str]:
        try:
            data = json.loads(body)
            
            # Kimi uses 'messages' with content, or 'prompt'
            messages = data.get('messages', [])
            if messages:
                last = messages[-1] if messages else {}
                if isinstance(last, dict):
                    return last.get('content', ''), data.get('chat_id', '')
            
            return data.get('prompt', ''), data.get('chat_id', '')
        except Exception:
            pass
        return self._fallback_text_extract(body), ''
    
    def _extract_ernie_web(self, body: bytes, headers: dict) -> Tuple[str, str]:
        try:
            data = json.loads(body)
            text = data.get('text', '') or data.get('query', '') or data.get('prompt', '')
            session = data.get('sessionId', '') or data.get('session_id', '')
            return text, session
        except Exception:
            pass
        return self._fallback_text_extract(body), ''
    
    def _extract_qwen_web(self, body: bytes, headers: dict) -> Tuple[str, str]:
        try:
            data = json.loads(body)
            
            # Qwen web sends in various formats
            contents = data.get('contents', [])
            if contents:
                texts = []
                for c in contents:
                    if isinstance(c, dict):
                        texts.append(c.get('content', '') or c.get('text', ''))
                return '\n'.join(texts), data.get('sessionId', '')
            
            prompt = data.get('prompt', '') or data.get('input', '')
            return prompt, data.get('sessionId', '')
        except Exception:
            pass
        return self._fallback_text_extract(body), ''
    
    def _extract_chatglm_web(self, body: bytes, headers: dict) -> Tuple[str, str]:
        try:
            data = json.loads(body)
            prompt = data.get('prompt', '') or data.get('query', '')
            conv_id = data.get('conversation_id', '')
            return prompt, conv_id
        except Exception:
            pass
        return self._fallback_text_extract(body), ''
    
    def _extract_gemini_web(self, body: bytes, headers: dict) -> Tuple[str, str]:
        # Gemini web uses a complex RPC format
        try:
            text = body.decode('utf-8', errors='replace')
            
            # Gemini sends data in a nested array format
            # Try to find the user's prompt in the raw text
            # Pattern: the prompt appears as a quoted string early in the payload
            matches = re.findall(r'"([^"]{10,500})"', text)
            if matches:
                # The longest quoted string is likely the prompt
                prompt = max(matches, key=len)
                return prompt, ''
        except Exception:
            pass
        return self._fallback_text_extract(body), ''
    
    def _extract_perplexity_web(self, body: bytes, headers: dict) -> Tuple[str, str]:
        try:
            text = body.decode('utf-8', errors='replace')
            # Socket.IO format: digits + json
            match = re.search(r'\d+(\[.+\])', text)
            if match:
                data = json.loads(match.group(1))
                if isinstance(data, list) and len(data) >= 2:
                    payload = data[1] if isinstance(data[1], dict) else {}
                    query = payload.get('query', '') or payload.get('text', '')
                    return query, payload.get('frontend_session_id', '')
        except Exception:
            pass
        return self._fallback_text_extract(body), ''
    
    def _extract_poe_web(self, body: bytes, headers: dict) -> Tuple[str, str]:
        try:
            data = json.loads(body)
            # Poe uses GraphQL
            variables = data.get('variables', {})
            query_text = variables.get('query', '') or variables.get('message', '')
            
            if not query_text:
                # Check in the GraphQL query for message sending
                gql = data.get('query', '')
                if 'sendMessage' in str(gql) or 'AddMessage' in str(gql):
                    query_text = variables.get('query', '') or variables.get('messageInput', {}).get('text', '')
            
            return query_text, variables.get('chatId', '')
        except Exception:
            pass
        return self._fallback_text_extract(body), ''
    
    def _extract_generic_web(self, body: bytes, headers: dict) -> Tuple[str, str]:
        """Generic extractor for any web UI."""
        return self._fallback_text_extract(body), ''
    
    #  Generic unknown web UI detection 
    
    def _detect_generic_webui(self, host: str, path: str, 
                              headers: dict, body: bytes) -> Optional[WebUIMatch]:
        """
        Detect AI web UIs we don't explicitly know about.
        Uses heuristics on path, body, and host.
        """
        score = 0
        signals = []
        
        # URL heuristics for web UI AI backends
        web_path_keywords = [
            (r'/chat/', 3), (r'/conversation', 4), (r'/completion', 5),
            (r'/message', 3), (r'/generate', 4), (r'/stream', 3),
            (r'/send', 2), (r'/query', 2), (r'/ask', 3),
            (r'/dialog', 3), (r'/backend-api/', 5), (r'/api/chat', 4),
        ]
        for pattern, s in web_path_keywords:
            if re.search(pattern, path, re.IGNORECASE):
                score += s
                signals.append(f'path:{pattern}(+{s})')
        
        # Host heuristics
        for kw in ['chat', 'ai', 'gpt', 'assistant', 'copilot', 'bot']:
            if kw in host:
                score += 3
                signals.append(f'host_keyword:{kw}(+3)')
                break
        
        # Body heuristics
        try:
            data = json.loads(body)
            if isinstance(data, dict):
                chat_fields = {'prompt', 'message', 'query', 'text', 'content',
                              'messages', 'input', 'conversation_id', 'chat_id',
                              'session_id', 'parent_message_id'}
                matched = chat_fields.intersection(data.keys())
                if matched:
                    score += len(matched) * 3
                    signals.append(f'body_fields:{matched}(+{len(matched)*3})')
                
                prompt_text = (
                    data.get('prompt', '') or data.get('message', '') or
                    data.get('query', '') or data.get('text', '') or
                    data.get('input', '')
                )
                if isinstance(prompt_text, str) and len(prompt_text) > 5:
                    if score >= 8:
                        return WebUIMatch(
                            is_ai=True,
                            provider=f'Unknown-Web({host})',
                            prompt_text=prompt_text,
                            response_text='',
                            confidence=min(score / 20.0, 0.9),
                            conversation_id=str(data.get('conversation_id', '') or 
                                              data.get('chat_id', '') or
                                              data.get('session_id', '')),
                            signals=signals
                        )
        except Exception:
            pass
        
        return None
    
    #  Response extraction for web UIs 
    
    def _extract_webui_stream(self, body: bytes, host: str) -> str:
        """Extract text from web UI streaming response."""
        try:
            text = body.decode('utf-8', errors='replace')
        except Exception:
            return ''
        
        full_text = []
        
        for line in text.split('\n'):
            line = line.strip()
            
            # Standard SSE
            if line.startswith('data: '):
                data_str = line[6:]
                if data_str in ('[DONE]', ''):
                    continue
                try:
                    data = json.loads(data_str)
                    if isinstance(data, dict):
                        # Try every common text field
                        for field in ['content', 'text', 'result', 'message',
                                     'delta', 'token', 'response']:
                            val = data.get(field, '')
                            if isinstance(val, str) and val:
                                full_text.append(val)
                                break
                            elif isinstance(val, dict):
                                inner = val.get('content', '') or val.get('text', '')
                                if inner:
                                    full_text.append(inner)
                                    break
                        
                        # ChatGPT specific: nested parts
                        parts = data.get('message', {})
                        if isinstance(parts, dict):
                            content = parts.get('content', {})
                            if isinstance(content, dict):
                                for part in content.get('parts', []):
                                    if isinstance(part, str):
                                        full_text.append(part)
                except (json.JSONDecodeError, Exception):
                    continue
        
        return ''.join(full_text)
    
    def _extract_webui_response_body(self, body: bytes, host: str) -> str:
        """Extract text from non-streaming web UI response."""
        try:
            data = json.loads(body)
            if isinstance(data, dict):
                # Try common response fields
                for field in ['response', 'result', 'content', 'text',
                             'message', 'answer', 'reply', 'output']:
                    val = data.get(field)
                    if isinstance(val, str) and len(val) > 5:
                        return val
                    if isinstance(val, dict):
                        for inner_field in ['content', 'text', 'parts']:
                            inner = val.get(inner_field)
                            if isinstance(inner, str):
                                return inner
                            if isinstance(inner, list):
                                return '\n'.join(str(p) for p in inner if isinstance(p, str))
                
                # ChatGPT specific nested response
                message = data.get('message', {})
                if isinstance(message, dict):
                    content = message.get('content', {})
                    if isinstance(content, dict):
                        parts = content.get('parts', [])
                        return '\n'.join(str(p) for p in parts if isinstance(p, str))
        except Exception:
            pass
        
        return self._fallback_text_extract(body)
    
    def _fallback_text_extract(self, body: bytes) -> str:
        """Last resort: find the longest readable string in the body."""
        try:
            text = body.decode('utf-8', errors='replace')
            # Try JSON first
            try:
                data = json.loads(text)
                return self._find_longest_string(data)
            except Exception:
                pass
            # Return raw if it looks like text
            if len(text) > 10 and text.isprintable():
                return text[:2000]
        except Exception:
            pass
        return ''
    
    def _find_longest_string(self, obj, depth=0) -> str:
        if depth > 6:
            return ''
        if isinstance(obj, str):
            return obj
        if isinstance(obj, dict):
            longest = ''
            for v in obj.values():
                c = self._find_longest_string(v, depth + 1)
                if len(c) > len(longest):
                    longest = c
            return longest
        if isinstance(obj, list):
            longest = ''
            for item in obj[:20]:
                c = self._find_longest_string(item, depth + 1)
                if len(c) > len(longest):
                    longest = c
            return longest
        return ''
```

### PATCH-C2: Fix Streaming Handler

```python
# patch_streaming.py — Correct mitmproxy streaming implementation

"""
The correct way to capture streaming responses in mitmproxy:

1. In responseheaders(), detect SSE and set flow.response.stream = True  
   (NOT a callable — mitmproxy changed API between versions)
2. DON'T try to capture in the streaming handler
3. Instead, let the response complete, then in response() read the 
   FULL response.content which mitmproxy reassembles for us
4. For true streaming capture, use the tcp_message or 
   response chunks approach

Actually the simplest reliable approach: DON'T use streaming mode.
Set stream_large_bodies=0 (already done) and let mitmproxy buffer
everything. We get the complete response in response().
"""

# REPLACEMENT proxy_addon.py response handling:

def _handle_response_correct(self, flow):
    """Corrected response handler — no custom streaming."""
    req_result = self.pending.pop(flow.id, None)
    if req_result is None:
        return
    
    response_body = flow.response.content or b''
    
    # Check if this was a streaming response by content-type
    ct = flow.response.headers.get('content-type', '')
    is_sse = 'text/event-stream' in ct
    
    if is_sse:
        # mitmproxy has buffered the ENTIRE SSE stream for us
        # (because stream_large_bodies=0)
        response_text = self._extract_sse_text_universal(response_body)
        is_streaming = True
    else:
        resp_result = self.classifier.classify_response(
            status_code=flow.response.status_code,
            headers=dict(flow.response.headers),
            body=response_body,
            request_was_ai=True
        )
        response_text = resp_result.extracted_text
        is_streaming = False
    
    # Also try web UI response extraction
    if not response_text and hasattr(self, 'webui_classifier'):
        response_text = self.webui_classifier.classify_response(
            host=flow.request.host,
            headers=dict(flow.response.headers),
            body=response_body,
            is_streaming=is_sse
        )
    
    # Store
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
        response_body=response_body,
        prompt_text=req_result.extracted_text,
        response_text=response_text,
        provider=provider,
        model=req_result.model_hint,
        confidence=req_result.confidence,
        signals=req_result.signals,
        is_streaming=is_streaming
    )

def _extract_sse_text_universal(self, body: bytes) -> str:
    """Extract text from ANY SSE stream format."""
    try:
        text = body.decode('utf-8', errors='replace')
    except Exception:
        return ''
    
    full_text = []
    
    for line in text.split('\n'):
        line = line.strip()
        if not line.startswith('data:'):
            continue
        
        data_str = line[5:].strip()
        if data_str in ('[DONE]', '', 'null'):
            continue
        
        try:
            data = json.loads(data_str)
        except (json.JSONDecodeError, ValueError):
            continue
        
        if not isinstance(data, dict):
            continue
        
        extracted = self._extract_chunk_text(data)
        if extracted:
            full_text.append(extracted)
    
    return ''.join(full_text)

def _extract_chunk_text(self, data: dict) -> str:
    """Extract text from a single SSE data chunk (any provider)."""
    
    # OpenAI/compatible: choices[0].delta.content
    choices = data.get('choices', [])
    if choices and isinstance(choices, list):
        first = choices[0] if isinstance(choices[0], dict) else {}
        delta = first.get('delta', {})
        if isinstance(delta, dict):
            c = delta.get('content', '')
            if c:
                return c
        # Non-streaming response in SSE?
        msg = first.get('message', {})
        if isinstance(msg, dict):
            c = msg.get('content', '')
            if c:
                return c
        # Direct text
        t = first.get('text', '')
        if t:
            return t
    
    # Anthropic: type=content_block_delta, delta.text
    if data.get('type') == 'content_block_delta':
        delta = data.get('delta', {})
        if isinstance(delta, dict):
            return delta.get('text', '')
    
    # Ernie: result field
    result = data.get('result', '')
    if isinstance(result, str) and result:
        return result
    
    # ChatGPT web: message.content.parts
    message = data.get('message', {})
    if isinstance(message, dict):
        content = message.get('content', {})
        if isinstance(content, dict):
            parts = content.get('parts', [])
            return ''.join(str(p) for p in parts if isinstance(p, str))
    
    # Generic: content, text, token
    for field in ['content', 'text', 'token', 'response']:
        val = data.get(field)
        if isinstance(val, str) and val:
            return val
    
    return ''
```

### PATCH-C3: Fix Vault Schema

```python
# patch_vault.py — Fixed schema and WAL mode

FIXED_SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA busy_timeout=5000;
PRAGMA synchronous=NORMAL;

CREATE TABLE IF NOT EXISTS conversations (
    rowid           INTEGER PRIMARY KEY AUTOINCREMENT,
    id              TEXT UNIQUE NOT NULL,
    timestamp       TEXT NOT NULL,
    provider        TEXT DEFAULT 'unknown',
    model           TEXT DEFAULT 'unknown',
    
    request_host    TEXT,
    request_url     TEXT,
    request_method  TEXT,
    
    prompt_text     TEXT,
    response_text   TEXT,
    
    confidence      REAL,
    signals         TEXT,
    is_streaming    INTEGER DEFAULT 0,
    
    request_headers  TEXT,
    request_body     BLOB,
    response_headers TEXT,
    response_body    BLOB,
    response_status  INTEGER,
    
    prompt_hash     TEXT,
    prompt_chars    INTEGER,
    response_chars  INTEGER,
    
    session_id      TEXT DEFAULT '',
    
    tags            TEXT DEFAULT '[]',
    notes           TEXT DEFAULT '',
    flagged         INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_id ON conversations(id);
CREATE INDEX IF NOT EXISTS idx_timestamp ON conversations(timestamp);
CREATE INDEX IF NOT EXISTS idx_provider ON conversations(provider);
CREATE INDEX IF NOT EXISTS idx_model ON conversations(model);
CREATE INDEX IF NOT EXISTS idx_prompt_hash ON conversations(prompt_hash);
CREATE INDEX IF NOT EXISTS idx_session ON conversations(session_id);
CREATE INDEX IF NOT EXISTS idx_host ON conversations(request_host);

CREATE TABLE IF NOT EXISTS domains (
    domain          TEXT PRIMARY KEY,
    first_seen      TEXT,
    last_seen       TEXT,
    hit_count       INTEGER DEFAULT 0,
    is_ai           INTEGER DEFAULT 0,
    avg_confidence  REAL DEFAULT 0,
    provider_label  TEXT DEFAULT '',
    is_webui        INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS capture_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp       TEXT,
    event_type      TEXT,     -- 'capture', 'miss', 'error', 'bypass'
    host            TEXT,
    path            TEXT,
    details         TEXT
);

CREATE INDEX IF NOT EXISTS idx_capture_log_ts ON capture_log(timestamp);
CREATE INDEX IF NOT EXISTS idx_capture_log_type ON capture_log(event_type);

-- FTS with explicit rowid reference
CREATE VIRTUAL TABLE IF NOT EXISTS conversations_fts USING fts5(
    prompt_text, response_text, provider, model,
    content='conversations',
    content_rowid='rowid'
);

CREATE TRIGGER IF NOT EXISTS trg_fts_insert 
AFTER INSERT ON conversations BEGIN
    INSERT INTO conversations_fts(rowid, prompt_text, response_text, provider, model)
    VALUES (new.rowid, new.prompt_text, new.response_text, new.provider, new.model);
END;

CREATE TRIGGER IF NOT EXISTS trg_fts_delete 
AFTER DELETE ON conversations BEGIN
    INSERT INTO conversations_fts(conversations_fts, rowid, prompt_text, response_text, provider, model)
    VALUES ('delete', old.rowid, old.prompt_text, old.response_text, old.provider, old.model);
END;

CREATE TRIGGER IF NOT EXISTS trg_fts_update
AFTER UPDATE ON conversations BEGIN
    INSERT INTO conversations_fts(conversations_fts, rowid, prompt_text, response_text, provider, model)
    VALUES ('delete', old.rowid, old.prompt_text, old.response_text, old.provider, old.model);
    INSERT INTO conversations_fts(rowid, prompt_text, response_text, provider, model)
    VALUES (new.rowid, new.prompt_text, new.response_text, new.provider, new.model);
END;
"""
```

### PATCH-C4: Fix Transparent Proxy Capabilities

```bash
# patch_transparent.sh — Fix proxy user capabilities

# Option A: Give mitmproxy the capability to read original destinations
# WITHOUT running as root
setcap 'cap_net_admin+ep cap_net_bind_service+ep' /opt/aitk/venv/bin/python3

# Option B (simpler, recommended): Run mitmproxy as root but 
# with restricted permissions. Since we own the machine, this is fine.
# Change aitk-ctl.sh to NOT use sudo -u aitk for mitmdump.
# Instead, use iptables owner match by GID or a mark-based approach.

# The real fix — in aitk-ctl.sh, replace:
#   sudo -u "$PROXY_USER" mitmdump ...
# With:
#   mitmdump ...  (run as root)
# And change iptables to exclude by PID tracking instead:

# Use cgroup-based exclusion or a dedicated network namespace.
# Simplest approach: run proxy as root, exclude by port instead of UID.

# CORRECTED iptables rules:
iptables -t nat -A AITK_REDIRECT -p tcp --sport "$PROXY_PORT" -j RETURN
iptables -t nat -A AITK_REDIRECT -p tcp --dport "$PROXY_PORT" -j RETURN
```

### PATCH-M6: Exclude Self-Traffic

```python
# patch_self_exclude.py — Prevent AITK's own AI calls from being captured

SELF_MARKER_HEADER = 'X-AITK-Internal'
SELF_MARKER_VALUE = 'true'

# In GenericHTTPBackend._call(), add the marker header:
def _call_patched(self, messages):
    # ... existing code ...
    headers['X-AITK-Internal'] = 'true'
    # ... rest of call ...

# In proxy_addon.py, check for marker:
def _handle_request_patched(self, flow):
    # Skip our own AI backend calls
    if flow.request.headers.get('X-AITK-Internal') == 'true':
        return
    # ... rest of handler ...
```

---

## PART 3: THE DIAGNOSTIC ENGINE

```python
# diagnostics.py — Gap detection, debug sessions, health checks
# This is the "doctor" that knows what's working and what's not.

"""
DIAGNOSTIC ENGINE

When a user asks "when was my last chatgpt.com message" and we
can't answer, we need to EXPLAIN WHY and HELP FIX IT.

This module:
1. Tests every layer of the capture pipeline
2. Identifies exactly what's broken
3. Generates actionable fix instructions
4. Uses the user's AI API to have an intelligent debug conversation
"""

import subprocess
import socket
import ssl
import json
import os
import re
import shutil
import time
import sqlite3
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime, timezone

@dataclass
class DiagnosticResult:
    test_name: str
    status: str       # 'pass', 'fail', 'warn', 'skip'
    message: str
    fix_hint: str
    details: dict = field(default_factory=dict)
    severity: str = 'info'  # 'critical', 'high', 'medium', 'low', 'info'


class DiagnosticEngine:
    """
    Comprehensive diagnostic engine for the capture pipeline.
    
    Tests the entire chain:
      USER APP → DNS → FIREWALL → PROXY → TLS → CLASSIFIER → VAULT
    """
    
    def __init__(self, vault_path=None):
        self.install_dir = Path('/opt/aitk')
        self.data_dir = Path.home() / '.aitk'
        self.vault_path = vault_path or self.data_dir / 'vault.db'
        self.results = []
    
    def run_all(self) -> list:
        """Run ALL diagnostics and return results."""
        self.results = []
        
        # Layer 1: Core infrastructure
        self._test_proxy_running()
        self._test_proxy_port()
        self._test_iptables_rules()
        self._test_ipv6_rules()
        self._test_quic_blocked()
        
        # Layer 2: TLS/Certificate chain
        self._test_ca_cert_exists()
        self._test_ca_system_trust()
        self._test_ca_nss_trust()
        self._test_ca_python_trust()
        self._test_ca_node_trust()
        self._test_ca_java_trust()
        self._test_ca_env_vars()
        
        # Layer 3: Actual capture verification
        self._test_api_capture()
        self._test_webui_capture()
        self._test_streaming_capture()
        
        # Layer 4: Data integrity
        self._test_vault_db()
        self._test_fts_index()
        self._test_vault_writable()
        
        # Layer 5: Known provider connectivity
        self._test_provider_reachability()
        
        # Layer 6: DNS
        self._test_doh_disabled()
        
        # Layer 7: Self-test
        self._test_watchdog()
        self._test_disk_space()
        
        return self.results
    
    def run_targeted(self, target: str) -> list:
        """Run diagnostics for a specific provider/domain."""
        self.results = []
        
        # If target looks like a domain
        if '.' in target:
            self._test_domain_capture(target)
        else:
            # Target is a provider name
            provider_domains = {
                'chatgpt': ['chatgpt.com', 'chat.openai.com', 'api.openai.com'],
                'openai': ['api.openai.com', 'chatgpt.com'],
                'claude': ['claude.ai', 'api.anthropic.com'],
                'anthropic': ['api.anthropic.com', 'claude.ai'],
                'gemini': ['gemini.google.com', 'generativelanguage.googleapis.com'],
                'deepseek': ['chat.deepseek.com', 'api.deepseek.com'],
                'kimi': ['kimi.moonshot.cn', 'api.moonshot.cn'],
                'moonshot': ['kimi.moonshot.cn', 'api.moonshot.cn'],
                'ernie': ['yiyan.baidu.com', 'aip.baidubce.com'],
                'qwen': ['tongyi.aliyun.com', 'dashscope.aliyuncs.com'],
                'chatglm': ['chatglm.cn', 'open.bigmodel.cn'],
                'zhipu': ['chatglm.cn', 'open.bigmodel.cn'],
                'perplexity': ['perplexity.ai', 'api.perplexity.ai'],
                'grok': ['grok.x.ai', 'api.x.ai'],
                'mistral': ['chat.mistral.ai', 'api.mistral.ai'],
            }
            
            domains = provider_domains.get(target.lower(), [target])
            for domain in domains:
                self._test_domain_capture(domain)
        
        return self.results
    
    # 
    # INDIVIDUAL TESTS
    # 
    
    def _test_proxy_running(self):
        try:
            result = subprocess.run(
                ['pgrep', '-f', 'mitmdump.*proxy_addon'],
                capture_output=True, timeout=5
            )
            if result.returncode == 0:
                pids = result.stdout.decode().strip().split('\n')
                self.results.append(DiagnosticResult(
                    test_name='Proxy Process',
                    status='pass',
                    message=f'mitmproxy running (PID: {", ".join(pids)})',
                    fix_hint='',
                    severity='critical'
                ))
            else:
                self.results.append(DiagnosticResult(
                    test_name='Proxy Process',
                    status='fail',
                    message='mitmproxy is NOT running',
                    fix_hint='Run: sudo aitk start',
                    severity='critical'
                ))
        except Exception as e:
            self.results.append(DiagnosticResult(
                test_name='Proxy Process',
                status='fail',
                message=f'Could not check proxy: {e}',
                fix_hint='Run: sudo aitk start',
                severity='critical'
            ))
    
    def _test_proxy_port(self):
        port = int(os.environ.get('AITK_PROXY_PORT', '9876'))
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex(('127.0.0.1', port))
            sock.close()
            if result == 0:
                self.results.append(DiagnosticResult(
                    test_name='Proxy Port',
                    status='pass',
                    message=f'Port {port} is listening',
                    fix_hint='',
                    severity='critical'
                ))
            else:
                self.results.append(DiagnosticResult(
                    test_name='Proxy Port',
                    status='fail',
                    message=f'Port {port} is NOT listening',
                    fix_hint=f'Check if mitmproxy started correctly. Look at logs.',
                    severity='critical'
                ))
        except Exception as e:
            self.results.append(DiagnosticResult(
                test_name='Proxy Port',
                status='fail',
                message=f'Port check failed: {e}',
                fix_hint='',
                severity='critical'
            ))
    
    def _test_iptables_rules(self):
        try:
            result = subprocess.run(
                ['iptables', '-t', 'nat', '-L', 'AITK_REDIRECT', '-n'],
                capture_output=True, timeout=5
            )
            output = result.stdout.decode()
            
            has_443 = ':9876' in output or 'dpt:443' in output
            has_80 = 'dpt:80' in output
            
            if has_443:
                self.results.append(DiagnosticResult(
                    test_name='iptables HTTPS Redirect',
                    status='pass',
                    message='Port 443 redirected to proxy',
                    fix_hint='',
                    details={'rules': output},
                    severity='critical'
                ))
            else:
                self.results.append(DiagnosticResult(
                    test_name='iptables HTTPS Redirect',
                    status='fail',
                    message='Port 443 is NOT redirected — HTTPS traffic bypasses proxy',
                    fix_hint='Run: sudo aitk start (to apply firewall rules)',
                    severity='critical'
                ))
        except FileNotFoundError:
            self.results.append(DiagnosticResult(
                test_name='iptables',
                status='fail',
                message='iptables not found',
                fix_hint='Install iptables: sudo apt install iptables',
                severity='critical'
            ))
        except Exception as e:
            self.results.append(DiagnosticResult(
                test_name='iptables',
                status='fail',
                message=f'iptables check failed: {e}',
                fix_hint='Run diagnostics as root: sudo aitk chat',
                severity='critical'
            ))
    
    def _test_ipv6_rules(self):
        try:
            result = subprocess.run(
                ['ip6tables', '-t', 'nat', '-L', 'AITK_REDIRECT', '-n'],
                capture_output=True, timeout=5
            )
            if result.returncode == 0 and 'REDIRECT' in result.stdout.decode():
                self.results.append(DiagnosticResult(
                    test_name='IPv6 Redirect',
                    status='pass',
                    message='IPv6 traffic also redirected',
                    fix_hint='',
                    severity='high'
                ))
            else:
                self.results.append(DiagnosticResult(
                    test_name='IPv6 Redirect',
                    status='warn',
                    message='IPv6 redirect not active — IPv6 traffic may bypass proxy',
                    fix_hint='Most AI APIs use IPv4. Low risk but run: sudo aitk start',
                    severity='high'
                ))
        except Exception:
            self.results.append(DiagnosticResult(
                test_name='IPv6 Redirect',
                status='skip',
                message='ip6tables not available',
                fix_hint='',
                severity='low'
            ))
    
    def _test_quic_blocked(self):
        try:
            result = subprocess.run(
                ['iptables', '-L', 'OUTPUT', '-n'],
                capture_output=True, timeout=5
            )
            output = result.stdout.decode()
            if 'udp dpt:443' in output and 'DROP' in output:
                self.results.append(DiagnosticResult(
                    test_name='QUIC/HTTP3 Blocked',
                    status='pass',
                    message='UDP 443 blocked — browsers forced to use TCP',
                    fix_hint='',
                    severity='high'
                ))
            else:
                self.results.append(DiagnosticResult(
                    test_name='QUIC/HTTP3 Blocked',
                    status='warn',
                    message='QUIC not blocked — Chrome may bypass proxy for Google AI',
                    fix_hint='Add: iptables -A OUTPUT -p udp --dport 443 -j DROP',
                    severity='high'
                ))
        except Exception:
            pass
    
    def _test_ca_cert_exists(self):
        ca_paths = [
            Path.home() / '.mitmproxy' / 'mitmproxy-ca-cert.pem',
            Path('/opt/aitk/mitmproxy-conf/mitmproxy-ca-cert.pem'),
        ]
        found = None
        for p in ca_paths:
            if p.exists():
                found = p
                break
        
        if found:
            self.results.append(DiagnosticResult(
                test_name='CA Certificate File',
                status='pass',
                message=f'Found at {found}',
                fix_hint='',
                severity='critical'
            ))
        else:
            self.results.append(DiagnosticResult(
                test_name='CA Certificate File',
                status='fail',
                message='CA certificate not found',
                fix_hint='Re-run installer: sudo bash /opt/aitk/install.sh',
                severity='critical'
            ))
    
    def _test_ca_system_trust(self):
        """Test if CA is in the system trust store."""
        try:
            # Try to connect to a known HTTPS host through our proxy
            result = subprocess.run(
                ['curl', '-s', '-o', '/dev/null', '-w', '%{http_code}',
                 'https://api.openai.com/v1/models', '--max-time', '5'],
                capture_output=True, timeout=10
            )
            status = result.stdout.decode().strip()
            if status in ('200', '401', '403'):
                self.results.append(DiagnosticResult(
                    test_name='System CA Trust (curl)',
                    status='pass',
                    message=f'curl trusts CA (got HTTP {status} from OpenAI)',
                    fix_hint='',
                    severity='critical'
                ))
            elif status == '000':
                self.results.append(DiagnosticResult(
                    test_name='System CA Trust (curl)',
                    status='fail',
                    message='curl cannot connect — CA not trusted or proxy down',
                    fix_hint='Check: curl -v https://api.openai.com 2>&1 | grep -i cert',
                    severity='critical'
                ))
            else:
                self.results.append(DiagnosticResult(
                    test_name='System CA Trust (curl)',
                    status='pass',
                    message=f'curl connects (HTTP {status})',
                    fix_hint='',
                    severity='critical'
                ))
        except Exception as e:
            self.results.append(DiagnosticResult(
                test_name='System CA Trust',
                status='warn',
                message=f'Could not test: {e}',
                fix_hint='',
                severity='critical'
            ))
    
    def _test_ca_nss_trust(self):
        try:
            result = subprocess.run(
                ['certutil', '-L', '-d', f'sql:{Path.home()}/.pki/nssdb'],
                capture_output=True, timeout=5
            )
            output = result.stdout.decode()
            if 'AITK' in output:
                self.results.append(DiagnosticResult(
                    test_name='NSS CA Trust (Chrome)',
                    status='pass', message='CA in NSS database',
                    fix_hint='', severity='high'
                ))
            else:
                self.results.append(DiagnosticResult(
                    test_name='NSS CA Trust (Chrome)',
                    status='warn',
                    message='CA not found in NSS — Chrome may reject proxy',
                    fix_hint='certutil -A -n "AITK CA" -t "TC,," -i ~/.mitmproxy/mitmproxy-ca-cert.pem -d sql:~/.pki/nssdb',
                    severity='high'
                ))
        except FileNotFoundError:
            self.results.append(DiagnosticResult(
                test_name='NSS CA Trust',
                status='skip', message='certutil not installed',
                fix_hint='Install: sudo apt install libnss3-tools',
                severity='medium'
            ))
        except Exception:
            pass
    
    def _test_ca_python_trust(self):
        try:
            import certifi
            ca_bundle = certifi.where()
            with open(ca_bundle, 'r') as f:
                content = f.read()
            if 'AITK' in content or 'mitmproxy' in content:
                self.results.append(DiagnosticResult(
                    test_name='Python certifi Trust',
                    status='pass', message=f'CA in {ca_bundle}',
                    fix_hint='', severity='high'
                ))
            else:
                self.results.append(DiagnosticResult(
                    test_name='Python certifi Trust',
                    status='warn',
                    message='CA not in Python certifi — Python AI SDKs may fail',
                    fix_hint=f'Append CA to {ca_bundle}',
                    severity='high'
                ))
        except ImportError:
            self.results.append(DiagnosticResult(
                test_name='Python certifi',
                status='skip', message='certifi not installed',
                fix_hint='', severity='low'
            ))
    
    def _test_ca_node_trust(self):
        env_val = os.environ.get('NODE_EXTRA_CA_CERTS', '')
        if env_val and Path(env_val).exists():
            self.results.append(DiagnosticResult(
                test_name='Node.js CA Trust',
                status='pass',
                message=f'NODE_EXTRA_CA_CERTS={env_val}',
                fix_hint='', severity='high'
            ))
        else:
            self.results.append(DiagnosticResult(
                test_name='Node.js CA Trust',
                status='warn',
                message='NODE_EXTRA_CA_CERTS not set — Node.js apps may reject proxy',
                fix_hint='Source /etc/profile.d/aitk-ca.sh or restart shell',
                severity='high'
            ))
    
    def _test_ca_java_trust(self):
        # Quick check if JAVA_TOOL_OPTIONS is set
        java_opts = os.environ.get('JAVA_TOOL_OPTIONS', '')
        if 'trustStore' in java_opts:
            self.results.append(DiagnosticResult(
                test_name='Java CA Trust',
                status='pass', message='JAVA_TOOL_OPTIONS set',
                fix_hint='', severity='medium'
            ))
        else:
            self.results.append(DiagnosticResult(
                test_name='Java CA Trust',
                status='skip', message='Java trust not configured (OK if no Java AI apps)',
                fix_hint='', severity='low'
            ))
    
    def _test_ca_env_vars(self):
        required_vars = {
            'SSL_CERT_FILE': 'System SSL',
            'REQUESTS_CA_BUNDLE': 'Python requests',
            'CURL_CA_BUNDLE': 'curl',
            'NODE_EXTRA_CA_CERTS': 'Node.js',
        }
        missing = []
        for var, desc in required_vars.items():
            val = os.environ.get(var, '')
            if not val or not Path(val).exists():
                missing.append(f'{var} ({desc})')
        
        if not missing:
            self.results.append(DiagnosticResult(
                test_name='CA Environment Variables',
                status='pass', message='All CA env vars set',
                fix_hint='', severity='high'
            ))
        else:
            self.results.append(DiagnosticResult(
                test_name='CA Environment Variables',
                status='warn',
                message=f'Missing: {", ".join(missing)}',
                fix_hint='Run: source /etc/profile.d/aitk-ca.sh',
                severity='high'
            ))
    
    def _test_api_capture(self):
        """Send a real test request through the proxy to verify capture."""
        try:
            import urllib.request
            
            # Send a minimal AI-shaped request to a test endpoint
            # We use httpbin or a local echo, but shaped like an AI request
            test_payload = json.dumps({
                'model': 'aitk-diagnostic-test',
                'messages': [
                    {'role': 'user', 'content': f'AITK_DIAGNOSTIC_TEST_{int(time.time())}'}
                ],
                'max_tokens': 1
            }).encode()
            
            # Try sending to a known AI endpoint (will get auth error, but proxy should capture)
            req = urllib.request.Request(
                'https://api.openai.com/v1/chat/completions',
                data=test_payload,
                headers={
                    'Content-Type': 'application/json',
                    'Authorization': 'Bearer aitk-test-not-real'
                }
            )
            
            try:
                urllib.request.urlopen(req, timeout=5)
            except Exception:
                pass  # We expect auth failure; we just need proxy to see it
            
            # Check if it was captured
            time.sleep(1)
            
            conn = sqlite3.connect(str(self.vault_path))
            row = conn.execute(
                "SELECT id FROM conversations WHERE model = 'aitk-diagnostic-test' ORDER BY timestamp DESC LIMIT 1"
            ).fetchone()
            conn.close()
            
            if row:
                self.results.append(DiagnosticResult(
                    test_name='Live Capture Test',
                    status='pass',
                    message='Test request was captured successfully!',
                    fix_hint='',
                    severity='critical'
                ))
            else:
                self.results.append(DiagnosticResult(
                    test_name='Live Capture Test',
                    status='fail',
                    message='Test request was NOT captured — proxy may not be intercepting',
                    fix_hint='Check: iptables rules, proxy status, CA trust',
                    severity='critical'
                ))
        except Exception as e:
            self.results.append(DiagnosticResult(
                test_name='Live Capture Test',
                status='fail',
                message=f'Test failed: {e}',
                fix_hint='Likely CA trust issue. Check certificate installation.',
                severity='critical'
            ))
    
    def _test_webui_capture(self):
        """Check if we have any web UI captures."""
        try:
            conn = sqlite3.connect(str(self.vault_path))
            webui_hosts = ['chatgpt.com', 'chat.openai.com', 'claude.ai',
                          'chat.deepseek.com', 'kimi.moonshot.cn']
            
            for host in webui_hosts:
                row = conn.execute(
                    "SELECT COUNT(*) FROM conversations WHERE request_host LIKE ?",
                    (f'%{host}%',)
                ).fetchone()
                count = row[0] if row else 0
                
                if count > 0:
                    self.results.append(DiagnosticResult(
                        test_name=f'Web UI Capture ({host})',
                        status='pass',
                        message=f'{count} conversations captured from {host}',
                        fix_hint='', severity='info'
                    ))
            
            conn.close()
        except Exception:
            pass
    
    def _test_streaming_capture(self):
        """Check if streaming responses have content."""
        try:
            conn = sqlite3.connect(str(self.vault_path))
            row = conn.execute("""
                SELECT COUNT(*) as total,
                       SUM(CASE WHEN response_chars > 0 THEN 1 ELSE 0 END) as with_response,
                       SUM(CASE WHEN response_chars = 0 THEN 1 ELSE 0 END) as empty_response
                FROM conversations 
                WHERE is_streaming = 1
            """).fetchone()
            conn.close()
            
            if row and row[0] > 0:
                total, with_resp, empty = row
                if empty > total * 0.1:  # More than 10% empty
                    self.results.append(DiagnosticResult(
                        test_name='Streaming Capture Quality',
                        status='warn',
                        message=f'{empty}/{total} streaming responses are empty — may be a capture bug',
                        fix_hint='Check mitmproxy stream_large_bodies setting',
                        severity='high'
                    ))
                else:
                    self.results.append(DiagnosticResult(
                        test_name='Streaming Capture Quality',
                        status='pass',
                        message=f'{with_resp}/{total} streaming responses captured with content',
                        fix_hint='', severity='medium'
                    ))
        except Exception:
            pass
    
    def _test_vault_db(self):
        if self.vault_path.exists():
            size = self.vault_path.stat().st_size
            self.results.append(DiagnosticResult(
                test_name='Vault Database',
                status='pass',
                message=f'Exists ({size / 1024:.0f} KB)',
                fix_hint='', severity='critical'
            ))
        else:
            self.results.append(DiagnosticResult(
                test_name='Vault Database',
                status='fail',
                message='vault.db not found',
                fix_hint='Will be created on first capture',
                severity='critical'
            ))
    
    def _test_fts_index(self):
        """Test if FTS search actually works."""
        try:
            conn = sqlite3.connect(str(self.vault_path))
            # Try an FTS query
            conn.execute("SELECT * FROM conversations_fts WHERE conversations_fts MATCH 'test' LIMIT 1")
            
            # Check FTS row count vs conversations row count
            fts_count = conn.execute("SELECT COUNT(*) FROM conversations_fts").fetchone()[0]
            conv_count = conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
            conn.close()
            
            if conv_count > 0 and fts_count == 0:
                self.results.append(DiagnosticResult(
                    test_name='Full-Text Search Index',
                    status='fail',
                    message=f'FTS index empty but {conv_count} conversations exist — search broken',
                    fix_hint='Rebuild: INSERT INTO conversations_fts(conversations_fts) VALUES("rebuild")',
                    severity='high'
                ))
            else:
                self.results.append(DiagnosticResult(
                    test_name='Full-Text Search Index',
                    status='pass',
                    message=f'FTS index has {fts_count} entries',
                    fix_hint='', severity='medium'
                ))
        except Exception as e:
            self.results.append(DiagnosticResult(
                test_name='Full-Text Search Index',
                status='fail',
                message=f'FTS query failed: {e}',
                fix_hint='May need schema rebuild',
                severity='high'
            ))
    
    def _test_vault_writable(self):
        try:
            conn = sqlite3.connect(str(self.vault_path))
            conn.execute("INSERT INTO capture_log (timestamp, event_type, details) VALUES (?, 'diagnostic', 'write test')",
                        (datetime.now(timezone.utc).isoformat(),))
            conn.commit()
            conn.close()
            self.results.append(DiagnosticResult(
                test_name='Vault Writable',
                status='pass', message='Database is writable',
                fix_hint='', severity='critical'
            ))
        except Exception as e:
            self.results.append(DiagnosticResult(
                test_name='Vault Writable',
                status='fail',
                message=f'Cannot write to vault: {e}',
                fix_hint='Check file permissions on ~/.aitk/vault.db',
                severity='critical'
            ))
    
    def _test_provider_reachability(self):
        """Test if major AI providers are reachable through the proxy."""
        providers = {
            'api.openai.com': 'OpenAI',
            'api.anthropic.com': 'Anthropic',
            'api.deepseek.com': 'DeepSeek',
            'dashscope.aliyuncs.com': 'Qwen',
        }
        
        for domain, name in providers.items():
            try:
                sock = socket.create_connection((domain, 443), timeout=5)
                ctx = ssl.create_default_context()
                try:
                    ssock = ctx.wrap_socket(sock, server_hostname=domain)
                    ssock.close()
                    self.results.append(DiagnosticResult(
                        test_name=f'Provider Reachable ({name})',
                        status='pass',
                        message=f'{domain} reachable with valid TLS',
                        fix_hint='', severity='info'
                    ))
                except ssl.SSLCertVerificationError:
                    self.results.append(DiagnosticResult(
                        test_name=f'Provider Reachable ({name})',
                        status='warn',
                        message=f'{domain} reachable but CA not trusted by Python ssl',
                        fix_hint='CA cert may not be in system store',
                        severity='high'
                    ))
                finally:
                    sock.close()
            except socket.timeout:
                self.results.append(DiagnosticResult(
                    test_name=f'Provider Reachable ({name})',
                    status='warn',
                    message=f'{domain} timeout — may be blocked or unreachable',
                    fix_hint='Check network/firewall',
                    severity='medium'
                ))
            except Exception as e:
                self.results.append(DiagnosticResult(
                    test_name=f'Provider Reachable ({name})',
                    status='warn',
                    message=f'{domain}: {e}',
                    fix_hint='',
                    severity='medium'
                ))
    
    def _test_doh_disabled(self):
        # Check Chrome policy
        policy_file = Path('/etc/opt/chrome/policies/managed/aitk-dns.json')
        if policy_file.exists():
            try:
                data = json.loads(policy_file.read_text())
                if data.get('DnsOverHttpsMode') == 'off':
                    self.results.append(DiagnosticResult(
                        test_name='DNS-over-HTTPS (Chrome)',
                        status='pass', message='DoH disabled via policy',
                        fix_hint='', severity='medium'
                    ))
                    return
            except Exception:
                pass
        
        self.results.append(DiagnosticResult(
            test_name='DNS-over-HTTPS',
            status='warn',
            message='DoH policy not found — browsers may resolve DNS over HTTPS',
            fix_hint='Create Chrome policy to disable DoH',
            severity='medium'
        ))
    
    def _test_watchdog(self):
        try:
            result = subprocess.run(
                ['pgrep', '-f', 'watchdog.sh'],
                capture_output=True, timeout=5
            )
            if result.returncode == 0:
                self.results.append(DiagnosticResult(
                    test_name='Watchdog Process',
                    status='pass', message='Watchdog running',
                    fix_hint='', severity='medium'
                ))
            else:
                self.results.append(DiagnosticResult(
                    test_name='Watchdog Process',
                    status='warn',
                    message='Watchdog not running — proxy crash will break internet',
                    fix_hint='Restart: sudo aitk start',
                    severity='high'
                ))
        except Exception:
            pass
    
    def _test_disk_space(self):
        usage = shutil.disk_usage(str(self.data_dir.parent))
        free_gb = usage.free / (1024**3)
        
        if free_gb < 1:
            self.results.append(DiagnosticResult(
                test_name='Disk Space',
                status='fail',
                message=f'Only {free_gb:.1f} GB free — vault may fail to write',
                fix_hint='Free disk space or move vault to another volume',
                severity='high'
            ))
        elif free_gb < 5:
            self.results.append(DiagnosticResult(
                test_name='Disk Space',
                status='warn',
                message=f'{free_gb:.1f} GB free',
                fix_hint='Consider cleaning old raw body data',
                severity='medium'
            ))
        else:
            self.results.append(DiagnosticResult(
                test_name='Disk Space',
                status='pass',
                message=f'{free_gb:.1f} GB free',
                fix_hint='', severity='info'
            ))
    
    def _test_domain_capture(self, domain: str):
        """Targeted test for a specific domain."""
        # 1. DNS resolution
        try:
            ips = socket.getaddrinfo(domain, 443)
            self.results.append(DiagnosticResult(
                test_name=f'DNS Resolution ({domain})',
                status='pass',
                message=f'Resolves to {ips[0][4][0]}',
                fix_hint='', severity='high'
            ))
        except socket.gaierror:
            self.results.append(DiagnosticResult(
                test_name=f'DNS Resolution ({domain})',
                status='fail',
                message=f'Cannot resolve {domain}',
                fix_hint='Check DNS settings',
                severity='high'
            ))
            return
        
        # 2. TLS connection through proxy
        try:
            ctx = ssl.create_default_context()
            with socket.create_connection((domain, 443), timeout=5) as sock:
                with ctx.wrap_socket(sock, server_hostname=domain) as ssock:
                    cert = ssock.getpeercert()
                    issuer = dict(x[0] for x in cert.get('issuer', []))
                    issuer_name = issuer.get('organizationName', issuer.get('commonName', 'unknown'))
                    
                    if 'mitmproxy' in issuer_name.lower() or 'aitk' in issuer_name.lower():
                        self.results.append(DiagnosticResult(
                            test_name=f'TLS Interception ({domain})',
                            status='pass',
                            message=f'Traffic IS being intercepted (cert issuer: {issuer_name})',
                            fix_hint='', severity='critical'
                        ))
                    else:
                        self.results.append(DiagnosticResult(
                            test_name=f'TLS Interception ({domain})',
                            status='fail',
                            message=f'Traffic NOT intercepted (cert issuer: {issuer_name}) — proxy bypassed!',
                            fix_hint='Check iptables rules and proxy status',
                            severity='critical'
                        ))
        except ssl.SSLCertVerificationError as e:
            self.results.append(DiagnosticResult(
                test_name=f'TLS Trust ({domain})',
                status='fail',
                message=f'SSL verification failed: {e}',
                fix_hint='CA cert not trusted. Re-run CA installation.',
                severity='critical'
            ))
        except Exception as e:
            self.results.append(DiagnosticResult(
                test_name=f'TLS Connection ({domain})',
                status='fail',
                message=f'Cannot connect: {e}',
                fix_hint='',
                severity='high'
            ))
        
        # 3. Check vault for this domain
        try:
            conn = sqlite3.connect(str(self.vault_path))
            row = conn.execute(
                "SELECT COUNT(*), MAX(timestamp) FROM conversations WHERE request_host LIKE ?",
                (f'%{domain}%',)
            ).fetchone()
            conn.close()
            
            count, last_ts = row if row else (0, None)
            if count > 0:
                self.results.append(DiagnosticResult(
                    test_name=f'Vault Data ({domain})',
                    status='pass',
                    message=f'{count} conversations captured (last: {last_ts[:19] if last_ts else "?"})',
                    fix_hint='', severity='info'
                ))
            else:
                self.results.append(DiagnosticResult(
                    test_name=f'Vault Data ({domain})',
                    status='warn',
                    message=f'No conversations from {domain} in vault',
                    fix_hint='If you have used this service, traffic may not be captured.',
                    severity='high'
                ))
        except Exception:
            pass


# 
# DEBUG SESSION — AI-POWERED INVESTIGATION
# 

class DebugSession:
    """
    Interactive AI-powered debug session.
    
    When the user asks something and we can't answer, this
    kicks in to systematically diagnose WHY and walk them
    through the fix.
    
    Uses the user's own AI API key to have an intelligent
    conversation about the diagnostic results.
    """
    
    SYSTEM_PROMPT = """You are the AITK diagnostic assistant. You help users debug 
why their AI conversation capture isn't working correctly.

You have access to diagnostic test results that tell you exactly what's 
working and what's broken in the capture pipeline.

The capture pipeline is:
1. User's app sends HTTPS request to AI provider
2. iptables/pf redirects traffic to local mitmproxy
3. mitmproxy decrypts TLS using a local CA certificate
4. Our classifier detects AI traffic by analyzing JSON body structure
5. Detected AI conversations are stored in a local SQLite database

When something is broken, you:
1. Explain WHAT is broken in simple terms
2. Explain WHY it matters (what traffic is being missed)
3. Give the EXACT command to fix it
4. Verify the fix worked

Keep responses concise and actionable. Use the diagnostic data provided.
Do NOT ask the user to run diagnostics — they've already been run.
Focus on interpreting results and giving fixes."""

    def __init__(self, diagnostic_engine: DiagnosticEngine, ui, vault):
        self.diag = diagnostic_engine
        self.ui = ui
        self.vault = vault
        
        # Set up AI backend using user's configured tokens
        self.api_url = os.environ.get('AITK_AI_URL', '')
        self.api_key = os.environ.get('AITK_AI_KEY', '')
        self.api_model = os.environ.get('AITK_AI_MODEL', '')
        
        # Fall back to common env vars
        if not self.api_key:
            self.api_key = (os.environ.get('OPENAI_API_KEY', '') or
                           os.environ.get('ANTHROPIC_API_KEY', '') or
                           os.environ.get('DEEPSEEK_API_KEY', ''))
        
        if not self.api_url:
            if os.environ.get('OPENAI_API_KEY'):
                self.api_url = 'https://api.openai.com/v1/chat/completions'
                self.api_model = self.api_model or 'gpt-4o-mini'
            elif os.environ.get('ANTHROPIC_API_KEY'):
                self.api_url = 'https://api.anthropic.com/v1/messages'
                self.api_model = self.api_model or 'claude-sonnet-4-20250514'
            elif os.environ.get('DEEPSEEK_API_KEY'):
                self.api_url = 'https://api.deepseek.com/v1/chat/completions'
                self.api_model = self.api_model or 'deepseek-chat'
        
        self.conversation_history = []
        self.diag_results = None
    
    def start(self, trigger_question: str = None):
        """Start a debug session, optionally triggered by a failed question."""
        
        self.ui.hr()
        self.ui.agent("[Search] Starting diagnostic debug session...")
        
        if not self.api_key:
            self.ui.agent(
                "[Warning]  No AI API key found. Running diagnostics in basic mode.\n"
                "       For AI-powered debugging, set one of:\n"
                "       OPENAI_API_KEY, ANTHROPIC_API_KEY, or DEEPSEEK_API_KEY"
            )
            # Fall back to non-AI diagnostics
            self._run_basic_debug(trigger_question)
            return
        
        self.ui.agent(f"Using {self.api_model} for diagnostic analysis...")
        print()
        
        # Run diagnostics
        self.ui.agent("Running full diagnostic suite...")
        self.diag_results = self.diag.run_all()
        
        # If there was a trigger question, run targeted diagnostics too
        if trigger_question:
            # Extract provider/domain from the question
            targeted = self._extract_target_from_question(trigger_question)
            if targeted:
                self.ui.agent(f"Running targeted diagnostics for: {targeted}")
                self.diag_results.extend(self.diag.run_targeted(targeted))
        
        # Format diagnostic results for AI
        diag_summary = self._format_diag_for_ai()
        
        # Get vault stats
        vault_stats = self.vault.stats()
        
        # Build initial context
        context = f"""
DIAGNOSTIC RESULTS:
{diag_summary}

VAULT STATISTICS:
{json.dumps(vault_stats, indent=2)}

USER'S ORIGINAL QUESTION: {trigger_question or 'General health check'}

Known domains in vault:
{self._get_vault_domains()}
"""
        
        # Start AI conversation
        self.conversation_history = [
            {'role': 'system', 'content': self.SYSTEM_PROMPT},
            {'role': 'user', 'content': f"Here are my diagnostic results. What's broken and how do I fix it?\n\n{context}"}
        ]
        
        # Get initial analysis
        response = self._call_ai(self.conversation_history)
        
        if response:
            self.ui.agent(response)
        else:
            self.ui.agent("Could not get AI analysis. Falling back to basic mode.")
            self._run_basic_debug(trigger_question)
            return
        
        # Interactive debug loop
        print()
        self.ui.agent(self.ui.dim("Ask follow-up questions or type 'exit' to end debug session"))
        
        while True:
            print()
            user_input = self.ui.prompt()
            
            if not user_input or user_input.lower() in ('exit', 'quit', 'done', 'back'):
                self.ui.agent("Debug session ended.")
                break
            
            # Special commands within debug session
            if user_input.lower() == 'rerun':
                self.ui.agent("Re-running diagnostics...")
                self.diag_results = self.diag.run_all()
                diag_summary = self._format_diag_for_ai()
                user_input = f"I re-ran diagnostics. Here are the new results:\n{diag_summary}\n\nDid the fixes work?"
            
            elif user_input.lower().startswith('fix '):
                # Auto-run a fix command
                fix_cmd = user_input[4:].strip()
                self.ui.agent(f"Running: {fix_cmd}")
                try:
                    result = subprocess.run(
                        fix_cmd, shell=True, capture_output=True, 
                        text=True, timeout=30
                    )
                    output = result.stdout + result.stderr
                    user_input = f"I ran the fix command: {fix_cmd}\nOutput:\n{output}\n\nDid it work? Should I run diagnostics again?"
                except Exception as e:
                    user_input = f"Fix command failed: {e}"
            
            elif user_input.lower() == 'report':
                self._print_full_report()
                continue
            
            # Send to AI
            self.conversation_history.append({'role': 'user', 'content': user_input})
            response = self._call_ai(self.conversation_history)
            
            if response:
                self.conversation_history.append({'role': 'assistant', 'content': response})
                self.ui.agent(response)
            else:
                self.ui.agent("AI backend unavailable. Try again.")
    
    def _call_ai(self, messages: list) -> Optional[str]:
        """Call the user's AI API."""
        import urllib.request
        
        try:
            payload = json.dumps({
                'model': self.api_model,
                'messages': messages,
                'max_tokens': 1000,
                'temperature': 0.3
            }).encode()
            
            headers = {
                'Content-Type': 'application/json',
                'X-AITK-Internal': 'true',   # Don't capture our own calls
            }
            
            if 'anthropic' in self.api_url:
                headers['x-api-key'] = self.api_key
                headers['anthropic-version'] = '2023-06-01'
                # Convert to Anthropic format
                system_msg = ''
                other_msgs = []
                for m in messages:
                    if m['role'] == 'system':
                        system_msg = m['content']
                    else:
                        other_msgs.append(m)
                
                payload = json.dumps({
                    'model': self.api_model,
                    'system': system_msg,
                    'messages': other_msgs,
                    'max_tokens': 1000
                }).encode()
            else:
                headers['Authorization'] = f'Bearer {self.api_key}'
            
            req = urllib.request.Request(self.api_url, data=payload, headers=headers)
            resp = urllib.request.urlopen(req, timeout=30)
            data = json.loads(resp.read())
            
            # OpenAI format
            if 'choices' in data:
                return data['choices'][0]['message']['content']
            # Anthropic format
            if 'content' in data:
                return data['content'][0]['text']
            
            return str(data)
            
        except Exception as e:
            return None
    
    def _extract_target_from_question(self, question: str) -> Optional[str]:
        """Extract provider/domain from user's question."""
        q = question.lower()
        
        providers = {
            'chatgpt': 'chatgpt', 'openai': 'openai', 'gpt': 'chatgpt',
            'claude': 'claude', 'anthropic': 'anthropic',
            'gemini': 'gemini', 'bard': 'gemini',
            'deepseek': 'deepseek',
            'kimi': 'kimi', 'moonshot': 'moonshot',
            'ernie': 'ernie', 'wenxin': 'ernie', '': 'ernie',
            'qwen': 'qwen', 'tongyi': 'qwen', '': 'qwen',
            'chatglm': 'chatglm', 'zhipu': 'chatglm', '': 'chatglm',
            'perplexity': 'perplexity',
            'grok': 'grok',
            'mistral': 'mistral',
        }
        
        for keyword, provider in providers.items():
            if keyword in q:
                return provider
        
        # Check for domain patterns
        domain_match = re.search(r'[a-zA-Z0-9][-a-zA-Z0-9]*\.[a-zA-Z]{2,}', question)
        if domain_match:
            return domain_match.group(0)
        
        return None
    
    def _format_diag_for_ai(self) -> str:
        lines = []
        for r in self.diag_results:
            icon = {'pass': '[OK]', 'fail': '[Error]', 'warn': '[Warning]', 'skip': '[Skip]'}.get(r.status, '?')
            lines.append(f"{icon} [{r.severity.upper()}] {r.test_name}: {r.message}")
            if r.fix_hint:
                lines.append(f"   Fix: {r.fix_hint}")
        return '\n'.join(lines)
    
    def _get_vault_domains(self) -> str:
        try:
            domains = self.vault.get_discovered_domains()
            if not domains:
                return "(none)"
            lines = []
            for d in domains[:20]:
                lines.append(f"  {d['domain']}: {d['hit_count']} hits, AI={d['is_ai']}, provider={d['provider_label']}")
            return '\n'.join(lines)
        except Exception:
            return "(error reading domains)"
    
    def _run_basic_debug(self, trigger_question=None):
        """Non-AI diagnostic output."""
        results = self.diag.run_all()
        
        if trigger_question:
            targeted = self._extract_target_from_question(trigger_question)
            if targeted:
                results.extend(self.diag.run_targeted(targeted))
        
        self._print_full_report(results)
    
    def _print_full_report(self, results=None):
        results = results or self.diag_results or []
        
        # Group by status
        failures = [r for r in results if r.status == 'fail']
        warnings = [r for r in results if r.status == 'warn']
        passes = [r for r in results if r.status == 'pass']
        
        self.ui.agent(f"DIAGNOSTIC REPORT: {len(passes)} pass, {len(warnings)} warn, {len(failures)} FAIL")
        print()
        
        if failures:
            print(f"       {self.ui.red(self.ui.bold('FAILURES (must fix):'))}")
            for r in failures:
                print(f"       {self.ui.red('[Error]')} {r.test_name}: {r.message}")
                if r.fix_hint:
                    print(f"          {self.ui.yellow('→')} {r.fix_hint}")
            print()
        
        if warnings:
            print(f"       {self.ui.yellow(self.ui.bold('WARNINGS (should fix):'))}")
            for r in warnings:
                print(f"       {self.ui.yellow('[Warning]')} {r.test_name}: {r.message}")
                if r.fix_hint:
                    print(f"          {self.ui.dim('→')} {r.fix_hint}")
            print()
        
        if passes:
            print(f"       {self.ui.green(self.ui.bold(f'PASSING ({len(passes)}):'))}")
            for r in passes:
                print(f"       {self.ui.green('[OK]')} {r.test_name}")
```

---

## PART 4: ENHANCED CHAT AGENT WITH GAP DETECTION

```python
# chat_agent_v2.py — Enhanced with gap detection and debug sessions

# Add these methods to the existing ChatAgent class and ToolExecutor:

class ToolExecutorV2(ToolExecutor):
    """Enhanced executor with gap detection and debug sessions."""
    
    def __init__(self, vault, ui):
        super().__init__(vault, ui)
        self.diag_engine = DiagnosticEngine()
        self.last_failed_question = None
    
    def execute(self, intent):
        """Enhanced execute with gap detection."""
        
        # Intercept questions we might not be able to answer
        if intent.action == 'search':
            return self._smart_search(intent)
        
        if intent.action == 'provider_query':
            return self._smart_provider_query(intent)
        
        if intent.action == 'debug':
            return self._start_debug(intent)
        
        if intent.action == 'diagnose':
            return self._run_diagnose(intent)
        
        return super().execute(intent)
    
    def _smart_search(self, intent):
        """Search with gap detection."""
        query = intent.params.get('query', '')
        
        results = self.vault.search(query)
        
        if results:
            # Normal search display
            self.do_search(intent.params)
            return True
        
        # NO RESULTS — but is it because we don't have the data,
        # or because the user never asked about this topic?
        
        self.ui.agent(f"No conversations found matching '{query}'.")
        print()
        
        # Check if we have ANY data from likely providers
        gap_analysis = self._analyze_gap(query, intent.raw_input)
        
        if gap_analysis:
            self.ui.agent(gap_analysis)
            print()
            self.ui.agent(
                "Would you like me to run a debug session to investigate? "
                "Type 'debug' to start."
            )
            self.last_failed_question = intent.raw_input
        
        return True
    
    def _analyze_gap(self, query: str, raw_question: str) -> Optional[str]:
        """Analyze WHY we might not have data the user expects."""
        
        # Extract time references
        time_words = {
            'last': 'recent', 'latest': 'recent', 'yesterday': 'yesterday',
            'today': 'today', 'this week': 'this_week', 
            'this morning': 'today', 'tonight': 'today',
            'just now': 'very_recent', 'earlier': 'today',
        }
        
        time_context = None
        raw_lower = raw_question.lower()
        for word, ctx in time_words.items():
            if word in raw_lower:
                time_context = ctx
                break
        
        # Extract provider references
        provider_map = {
            'chatgpt': ('chatgpt.com', 'ChatGPT Web'),
            'gpt': ('api.openai.com', 'OpenAI API'),
            'claude': ('claude.ai', 'Claude Web'),
            'gemini': ('gemini.google.com', 'Gemini Web'),
            'deepseek': ('chat.deepseek.com', 'DeepSeek Web'),
            'kimi': ('kimi.moonshot.cn', 'Kimi Web'),
            'perplexity': ('perplexity.ai', 'Perplexity'),
        }
        
        expected_provider = None
        expected_domain = None
        for kw, (domain, name) in provider_map.items():
            if kw in raw_lower:
                expected_provider = name
                expected_domain = domain
                break
        
        # Build gap report
        issues = []
        
        # Check if we have the provider at all
        stats = self.vault.stats()
        
        if stats['total_conversations'] == 0:
            return ("[Search] Your vault is completely empty — no AI conversations have been captured yet.\n"
                    "       This likely means capture isn't running or just started.")
        
        if expected_domain:
            # Check vault for this specific domain
            conn = self.vault.conn
            row = conn.execute(
                "SELECT COUNT(*), MAX(timestamp) FROM conversations WHERE request_host LIKE ?",
                (f'%{expected_domain}%',)
            ).fetchone()
            
            count, last_ts = row
            
            if count == 0:
                # Check the domains table
                domain_row = conn.execute(
                    "SELECT * FROM domains WHERE domain LIKE ?",
                    (f'%{expected_domain}%',)
                ).fetchone()
                
                if domain_row:
                    issues.append(
                        f"[Search] I see traffic to {expected_domain} in my domain log "
                        f"({dict(domain_row).get('hit_count', 0)} hits) but no "
                        f"conversations were classified as AI. The classifier "
                        f"may not recognize {expected_provider}'s web format."
                    )
                else:
                    issues.append(
                        f"[Search] I have ZERO records of any traffic to {expected_domain}.\n"
                        f"       Possible reasons:\n"
                        f"       • You haven't used {expected_provider} since capture started\n"
                        f"       • {expected_provider} traffic is bypassing the proxy\n"
                        f"       • The domain might be different than expected"
                    )
            
            elif time_context == 'very_recent':
                if last_ts:
                    last_dt = datetime.fromisoformat(last_ts.replace('Z', '+00:00'))
                    age = (datetime.now(timezone.utc) - last_dt).total_seconds()
                    if age > 300:  # More than 5 minutes ago
                        issues.append(
                            f"[Search] Last {expected_provider} capture was {int(age/60)} minutes ago.\n"
                            f"       If you just sent a message, it may not have been captured.\n"
                            f"       Check if capture is still active."
                        )
            
            else:
                issues.append(
                    f"[Search] I have {count} conversations from {expected_domain} "
                    f"(last: {last_ts[:19] if last_ts else '?'}) but none match '{query}'.\n"
                    f"       The conversation may exist but uses different words."
                )
        
        if not issues:
            issues.append(
                f"[Search] I have {stats['total_conversations']} total conversations "
                f"across {stats['unique_providers']} providers, but nothing "
                f"matches '{query}'."
            )
        
        return '\n       '.join(issues)
    
    def _start_debug(self, intent):
        """Start an AI-powered debug session."""
        trigger = self.last_failed_question or intent.params.get('question', '')
        
        session = DebugSession(self.diag_engine, self.ui, self.vault)
        session.start(trigger_question=trigger)
        return True
    
    def _run_diagnose(self, intent):
        """Run diagnostics without AI."""
        target = intent.params.get('target', '')
        
        if target:
            results = self.diag_engine.run_targeted(target)
        else:
            results = self.diag_engine.run_all()
        
        # Display results
        failures = [r for r in results if r.status == 'fail']
        warnings = [r for r in results if r.status == 'warn']
        passes = [r for r in results if r.status == 'pass']
        
        self.ui.agent(f"Diagnostic results: {len(passes)} [OK]  {len(warnings)} [Warning]  {len(failures)} [Error]")
        print()
        
        for r in failures:
            print(f"       [Error] {self.ui.bold(r.test_name)}: {r.message}")
            if r.fix_hint:
                print(f"          → {self.ui.yellow(r.fix_hint)}")
        
        for r in warnings:
            print(f"       [Warning]  {r.test_name}: {r.message}")
            if r.fix_hint:
                print(f"          → {self.ui.dim(r.fix_hint)}")
        
        print()
        
        if failures:
            self.ui.agent("Type 'debug' for AI-powered investigation of these issues.")
        else:
            self.ui.agent("All critical systems operational.")
        
        return True


#  Enhanced IntentEngine patterns for diagnostics 

DIAGNOSTIC_PATTERNS = [
    # Debug/diagnostic triggers
    (r'\b(debug|diagnos|troubleshoot|investigate|why.*not|not working|broken|fix)\b', 'debug', {}),
    (r'\b(gap|missing|lost|where.*my|can.t find)\b.*\b(data|conversation|message|chat)\b', 'debug', {}),
    (r'\b(health|check|test|verify|validate)\b.*\b(capture|proxy|system|pipeline)\b', 'diagnose', {}),
    (r'\bdiagnose\b\s*(.*)', 'diagnose', {'_extract': 'target'}),
    (r'\bcheck\s+(\S+)', 'diagnose', {'_extract': 'target'}),
    
    # Specific "when was my last X" questions
    (r'\bwhen\b.*\b(last|latest|recent|most recent)\b.*\b(message|chat|conversation|prompt|question)\b', 'last_message_query', {'_extract': 'query'}),
    (r'\blast\b.*\b(message|chat|conversation)\b.*\b(to|from|with|on)\b\s+(\S+)', 'last_message_query', {'_extract': 'query'}),
]
```

---

## PART 5: COMPLETE INTERACTION FLOW

```
USER SCENARIO: "When was my last chatgpt.com message sent?"


$ aitk chat

you → when was my last chatgpt.com message sent?

    IntentEngine classifies as 'last_message_query' 
     Extracts: provider=chatgpt, domain=chatgpt.com    
   

CASE A: We have the data


aitk → Your last ChatGPT message was sent:

       Time:    2025-01-17 14:32:05
       Prompt:  "Help me debug this Python async code..."
       Model:   gpt-4o
       
       Want to see the full conversation? (show abc123...)



CASE B: We DON'T have the data


aitk → No conversations found from chatgpt.com.

       [Search] I have ZERO records of any traffic to chatgpt.com.
       Possible reasons:
       • You haven't used ChatGPT since capture started
       • ChatGPT traffic is bypassing the proxy  
       • The web UI format isn't being detected
       
       Would you like me to run a debug session to investigate?
       Type 'debug' to start.

you → debug

aitk → [Search] Starting diagnostic debug session...
       Using gpt-4o-mini for diagnostic analysis...

       Running full diagnostic suite...
       Running targeted diagnostics for: chatgpt

       [OK] Proxy Process: mitmproxy running (PID: 12345)
       [OK] Proxy Port: Port 9876 listening  
       [OK] iptables HTTPS Redirect: Port 443 redirected
       [OK] CA Certificate: Found
       [OK] System CA Trust: curl connects
       [OK] NSS CA Trust: CA in Chrome database
       [Error] TLS Interception (chatgpt.com): Traffic NOT intercepted!
          cert issuer is "R11" (Let's Encrypt) not mitmproxy
       [Warning] QUIC Blocked: UDP 443 not blocked
       [OK] DNS Resolution (chatgpt.com): Resolves to 104.18.x.x

aitk → Based on the diagnostics, I can see the core problem:

       **ChatGPT.com traffic is NOT being intercepted by the proxy.**
       
       The TLS certificate for chatgpt.com shows "R11" (Let's Encrypt)  
       as the issuer instead of our proxy CA. This means your browser
       is connecting DIRECTLY to ChatGPT, bypassing the proxy entirely.
       
       This is likely caused by one of:
       
       1. **QUIC/HTTP3 bypass** — Chrome is using UDP to connect to 
          Cloudflare (which hosts chatgpt.com), which bypasses our 
          TCP-only iptables redirect.
          
       2. **iptables rule order** — A RETURN rule may be matching 
          before our REDIRECT rule.
       
       Let me fix QUIC first since that's the most likely cause:
       
       ```
       sudo iptables -I OUTPUT -p udp --dport 443 -j DROP
       sudo ip6tables -I OUTPUT -p udp --dport 443 -j DROP
       ```
       
       Should I run this fix?

you → yes, run it

aitk → Running: sudo iptables -I OUTPUT -p udp --dport 443 -j DROP
       Running: sudo ip6tables -I OUTPUT -p udp --dport 443 -j DROP
       Done.
       
       Now open ChatGPT in your browser, send a test message, 
       and come back. I'll check if it was captured.

you → ok I sent a test message

aitk → Let me check...
       
       Running targeted diagnostics for chatgpt...
       
       [OK] TLS Interception (chatgpt.com): Traffic IS being intercepted!
          (cert issuer: mitmproxy)
       [OK] Vault Data (chatgpt.com): 1 conversation captured 
          (last: 2025-01-17 15:02:33)
       
       [Success] **Fixed!** ChatGPT traffic is now being captured.
       
       Your test message was:
       "Testing AITK capture - hello world"
       
       QUIC was the issue. I've blocked it. This fix persists 
       until reboot. To make it permanent, I've added it to the
       startup script.

you → great, now when was my last chatgpt message?

aitk → Your last ChatGPT message was sent:
       
       Time:    2025-01-17 15:02:33
       Prompt:  "Testing AITK capture - hello world"
       Host:    chatgpt.com
       
       (This is also your first captured ChatGPT message.)

you → exit

aitk → Debug session ended. All fixes applied.
```

---

## PATCH FILE MANIFEST

```

  FILE                       FIXES                     SEVERITY        

  classifier_webui.py        GAP-C1: Web UI capture    CRITICAL        
                             chatgpt.com, claude.ai                    
                             12+ web UIs + generic                     

  proxy_addon.py (patched)   GAP-C2: Streaming fix     CRITICAL        
                             GAP-M6: Self-exclusion                    
                             GAP-H6: Body decompressn                  
                             Web UI integration                        

  vault.py (patched)         GAP-C3: Schema fix        CRITICAL        
                             GAP-H5: WAL mode                          
                             FTS trigger fix                           
                             Session tracking                          

  aitk-ctl.sh (patched)      GAP-C4: Transparent       CRITICAL        
                             proxy capabilities                        

  diagnostics.py             20+ diagnostic tests      NEW             
                             Provider reachability                     
                             Live capture test                         
                             Full pipeline validation                  

  debug_session.py           AI-powered investigation  NEW             
                             Auto-fix execution                        
                             Gap analysis engine                       

  chat_agent_v2.py           Smart search w/ gaps      ENHANCED        
                             Debug session trigger                     
                             Provider-aware queries                    

  install.sh (patched)       GAP-H3: pip upgrade safe  HIGH            
                             GAP-H4: Remove NODE_TLS                   
                             QUIC block at install                     
                             certifi watcher cron                      

  TOTAL GAPS FOUND:   23                                                
  TOTAL GAPS PATCHED: 21                                                
  REMAINING:          2 (cert pinning = unresolvable,                   
                        gRPC/protobuf = rare for text)                  

```
