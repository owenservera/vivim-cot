# AITK Development Admin Panel Specification

## Executive Summary

**Purpose:** Internal development tool for debugging and monitoring the AITK capture system.

**Focus Areas:**
1. Full system visibility
2. Extensibility for developers
3. Highly detailed tagging and flagging
4. Network traffic inspection
5. Real-time debugging capabilities

**Explicitly Out of Scope:**
- User-facing features
- End-user usability
- Data traffic control
- Consumer-friendly UI
- Marketing features

**Design Principle:** Function over form. Density over whitespace. Information over simplicity.

---

## 1. Technology Stack (Revised for Dev Tool)

### Core Stack

```json
{
  "runtime": "Node.js 20+",
  "framework": "React 18.2+",
  "build_tool": "Vite 5+",
  "language": "TypeScript 5.3+ (strict mode)",
  "styling": "Tailwind CSS 3.4+ (density-focused)",
  "state_management": "Zustand + Redux DevTools",
  "server_state": "TanStack Query",
  "real_time": "WebSocket (native)",
  "routing": "React Router 6+"
}
```

### Debugging-Specific Dependencies

```json
{
  "state_inspection": "Redux DevTools Extension",
  "component_inspection": "React DevTools",
  "network_inspection": "Custom network log viewer",
  "performance": "React Profiler, Web Vitals",
  "error_tracking": "Custom error boundary with stack traces",
  "hot_reload": "Vite HMR (instant)"
}
```

### Data Visualization (Dev-Focused)

```json
{
  "json_viewer": "react-json-view (request/response inspection)",
  "tables": "TanStack Table (dense mode, unlimited columns)",
  "virtualization": "TanStack Virtual (10,000+ rows)",
  "charts": "Recharts (technical charts only)",
  "syntax_highlighting": "PrismJS (code inspection)"
}
```

---

## 2. Core Panels

### 2.1 System State Panel (Always Visible)

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ AITK DEV PANEL v3.0  │  CAPTURE: [RUNNING] PID:12345 UPTIME:2h34m  │  PROXY: [LISTENING]│
│                      │  CERT: [VALID] expires:2027-03-27 hash:OK   │  DB: 45.6MB 1,234  │
│                      │  MEM: 256MB  CPU: 12%  DISK: 234GB free     │  WS: CONNECTED     │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

**State Variables (Real-time):**
- Capture: running/stopped/starting/stopping/error, PID, uptime, mode
- Proxy: listening/blocked/not_running, port, active_connections, total_requests
- Certificate: valid/expired/mismatch/expiring_soon, expires_at, hash_match
- Database: size_mb, conversation_count, last_write_ms, health_status
- System: cpu_percent, memory_mb, disk_mb, network_bytes_in, network_bytes_out
- WebSocket: connected/disconnected/reconnecting, latency_ms

---

### 2.2 Network Traffic Inspector (Primary Panel)

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ NETWORK TRAFFIC INSPECTOR                                    │ [Live] [Pause] [Clear]  │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│ Filters: [All Methods▼] [All Providers▼] [Confidence: 0-100%] [Host contains: _____]   │
│                                                                                        │
│ ┌──────┬────────┬──────────────┬─────────────┬──────────┬────────┬────────┬──────────┐ │
│ │ Time │ Method │ Host         │ Provider    │ Size     │ Conf   │ Status │ Signals  │ │
│ ├──────┼────────┼──────────────┼─────────────┼──────────┼────────┼────────┼──────────┤ │
│ │14:32 │ POST   │ api.openai.c │ OpenAI      │ 1.2KB    │ 95%    │ 200    │ 15/15    │ │
│ │14:31 │ POST   │ claude.ai    │ Anthropic   │ 890B     │ 92%    │ 200    │ 12/15    │ │
│ │14:30 │ POST   │ gemini.googl │ Google      │ 2.1KB    │ 98%    │ 200    │ 14/15    │ │
│ │14:29 │ POST   │ example.com  │ Unknown     │ 456B     │ 45%    │ 200    │ 5/15     │ │
│ └──────┴────────┴──────────────┴─────────────┴──────────┴────────┴────────┴──────────┘ │
│                                                                                        │
│ Showing 1-100 of 2,847 requests  │  Auto-scroll: [ON]  │  Row height: [Compact▼]      │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

**Request Detail View (Split Panel):**

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ Request Detail: abc123def456                                               [Copy All]   │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│ Tabs: [Headers] [Request Body] [Response Body] [Signals] [Timeline] [Raw]              │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                        │
│ HEADERS TAB:                                                                           │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ Request Headers:                                    │ Response Headers:            │ │
│ │ {                                                   │ {                            │ │
│ │   "content-type": "application/json",              │   "content-type": "applic... │ │
│ │   "authorization": "Bearer sk-...xyz",             │   "x-request-id": "req_..."  │ │
│ │   "user-agent": "Mozilla/5.0...",                  │   "x-ratelimit-remaining"... │ │
│ │   "content-length": "1234"                         │   "date": "Fri, 27 Mar..."   │ │
│ │ }                                                   │ }                            │ │
│ └─────────────────────────────────────────────────────┴────────────────────────────┘ │
│                                                                                        │
│ REQUEST BODY TAB:                                                                      │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ POST /v1/chat/completions                           │ [Format] [Minify] [Copy]    │ │
│ │ {                                                   │                              │ │
│ │   "model": "gpt-4",                                │                              │ │
│ │   "messages": [                                    │                              │ │
│ │     {                                              │                              │ │
│ │       "role": "user",                              │                              │ │
│ │       "content": "Explain quantum..."              │                              │ │
│ │     }                                              │                              │ │
│ │   ],                                               │                              │ │
│ │   "temperature": 0.7,                              │                              │ │
│ │   "max_tokens": 1024                               │                              │ │
│ │ }                                                   │                              │ │
│ └─────────────────────────────────────────────────────┴────────────────────────────┘ │
│                                                                                        │
│ SIGNALS TAB:                                                                           │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ Classification Breakdown                          │ Total Score: 95/100           │ │
│ │                                                   │ Confidence: 0.95              │ │
│ │ [✓] URL contains "/v1/chat"             +20 pts   │ Classification: OpenAI        │ │
│ │ [✓] JSON has "messages" array           +25 pts   │ Model detected: gpt-4         │ │
│ │ [✓] Response has "choices" array        +25 pts   │ Streaming: false              │ │
│ │ [✓] Headers contain "openai"            +10 pts   │ Duration: 2.3s                │ │
│ │ [✓] Model field matches known pattern   +15 pts   │ Tokens: 1,234                 │ │
│ │ [ ] Streaming format detected           +0 pts    │                               │ │
│ │ [✓] Error format matches                  +0 pts    │                               │ │
│ │                                                   │                               │ │
│ │ Signal Details:                                                                        │ │
│ │ Signal: "url_pattern"                                                                  │ │
│ │ Pattern: /v[0-9]+/chat/completions                                                    │ │
│ │ Matched: /v1/chat/completions                                                         │ │
│ │ Score: 20                                                                             │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ TIMELINE TAB:                                                                          │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ [Request Sent] ──────> [Headers Received] ──────> [Streaming] ──────> [Complete]  │ │
│ │     0ms                    234ms                  250ms              2,345ms       │ │
│ │                                                                                        │ │
│ │ Duration Breakdown:                                                                    │ │
│ │   DNS Lookup:        12ms  (0.5%)                                                     │ │
│ │   TCP Connection:    45ms  (1.9%)                                                     │ │
│ │   TLS Handshake:     89ms  (3.8%)                                                     │ │
│ │   Time to First Byte: 234ms (10.0%)                                                   │ │
│ │   Download:          1,965ms (83.8%)                                                  │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

---

### 2.3 Conversation Inspector (Secondary Panel)

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ CONVERSATION INSPECTOR                                              │ [Export] [Clear]│
├─────────────────────────────────────────────────────────────────────────────────────────┤
│ Advanced Filters:                                                                      │
│ Provider: [x] OpenAI [x] Anthropic [x] Google [x] DeepSeek [ ] Custom                 │
│ Model: [gpt-4] [gpt-3.5] [claude-3] [gemini-pro] [all]                                │
│ Confidence: [====o====|-----------] 50-100%                                           │
│ Date Range: [2024-01-01] to [2024-03-27]                                              │
│ Tags: [important] [bug] [false-positive] [edge-case] [+ Add]                          │
│ Flags: [x] Flagged only [ ] Exclude flagged                                           │
│ Signals: [x] Min 10 signals [ ] Any signals                                           │
│                                                                                        │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ ID (truncated)   │ Provider │ Model    │ Tags                    │ Flags │ Signals│ │
│ ├──────────────────┼──────────┼──────────┼─────────────────────────┼───────┼────────┤ │
│ │ abc123...456     │ OpenAI   │ gpt-4    │ [important] [edge-case] │ [!]   │ 15/15  │ │
│ │ def456...789     │ Anthropic│ claude-3 │ [bug]                   │ [?]   │ 12/15  │ │
│ │ ghi789...012     │ Google   │ gemini   │ [false-positive]        │       │ 8/15   │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ Selected: 3 conversations  │  Actions: [Add Tags] [Remove Tags] [Flag] [Export] [Del] │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Tagging System (Highly Detailed)

### 3.1 Tag Categories

```typescript
// Tag types for development debugging
type TagCategory = 
  | 'classification'    // Classification-related tags
  | 'quality'          // Data quality tags
  | 'debugging'        // Debug session tags
  | 'provider'         // Provider-specific tags
  | 'model'            // Model-specific tags
  | 'edge_case'        // Edge case tags
  | 'bug'              // Bug tracking tags
  | 'test'             // Test case tags

interface Tag {
  id: string
  name: string
  category: TagCategory
  color: string  // Hex color
  description: string
  auto_apply?: AutoApplyRule
  created_at: string
  usage_count: number
}
```

### 3.2 Built-in Development Tags

```typescript
const BUILTIN_TAGS = {
  // Classification confidence
  'high_confidence': { category: 'classification', color: '#22c55e' },  // >90%
  'medium_confidence': { category: 'classification', color: '#eab308' }, // 50-90%
  'low_confidence': { category: 'classification', color: '#ef4444' },    // <50%
  
  // Quality flags
  'false_positive': { category: 'quality', color: '#ef4444' },
  'false_negative': { category: 'quality', color: '#ef4444' },
  'misclassified': { category: 'quality', color: '#f97316' },
  'partial_match': { category: 'quality', color: '#eab308' },
  
  // Edge cases
  'edge_case': { category: 'edge_case', color: '#8b5cf6' },
  'unusual_format': { category: 'edge_case', color: '#8b5cf6' },
  'streaming': { category: 'edge_case', color: '#06b6d4' },
  'error_response': { category: 'edge_case', color: '#ef4444' },
  'rate_limited': { category: 'edge_case', color: '#f97316' },
  
  // Provider-specific
  'openai': { category: 'provider', color: '#10b981' },
  'anthropic': { category: 'provider', color: '#d97706' },
  'google': { category: 'provider', color: '#3b82f6' },
  'deepseek': { category: 'provider', color: '#6366f1' },
  
  // Debug sessions
  'needs_review': { category: 'debugging', color: '#ec4899' },
  'investigating': { category: 'debugging', color: '#ec4899' },
  'resolved': { category: 'debugging', color: '#22c55e' },
  'wont_fix': { category: 'debugging', color: '#6b7280' },
  
  // Test cases
  'test_case': { category: 'test', color: '#14b8a6' },
  'regression_test': { category: 'test', color: '#14b8a6' },
  'benchmark': { category: 'test', color: '#14b8a6' },
}
```

### 3.3 Auto-Apply Rules

```typescript
interface AutoApplyRule {
  condition: string  // Expression language
  tags: string[]     // Tags to apply
  priority: number   // Higher priority rules run first
}

const AUTO_APPLY_RULES: AutoApplyRule[] = [
  {
    condition: 'confidence < 0.5',
    tags: ['low_confidence'],
    priority: 100,
  },
  {
    condition: 'confidence >= 0.9',
    tags: ['high_confidence'],
    priority: 100,
  },
  {
    condition: 'response_status >= 400',
    tags: ['error_response'],
    priority: 90,
  },
  {
    condition: 'is_streaming === true',
    tags: ['streaming'],
    priority: 90,
  },
  {
    condition: 'provider === "unknown"',
    tags: ['misclassified'],
    priority: 80,
  },
  {
    condition: 'signals_matched < signals_total * 0.5',
    tags: ['partial_match'],
    priority: 80,
  },
]
```

### 3.4 Tag Management UI

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ TAG MANAGEMENT                                                                       │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│ Create Tag: [+ New Tag]                                                              │
│                                                                                        │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ Name              │ Category       │ Color  │ Count │ Auto-Rules │ Actions        │ │
│ ├───────────────────┼────────────────┼────────┼───────┼────────────┼────────────────┤ │
│ │ [●] important     │ debugging      │ #ec4899│  45   │ [2 rules]  │ [Edit][Delete] │ │
│ │ [●] false_pos     │ quality        │ #ef4444│  12   │ [1 rule]   │ [Edit][Delete] │ │
│ │ [●] edge_case     │ edge_case      │ #8b5cf6│  23   │ [0 rules]  │ [Edit][Delete] │ │
│ │ [●] needs_review  │ debugging      │ #ec4899│  8    │ [0 rules]  │ [Edit][Delete] │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ Auto-Apply Rules: [Manage Rules]                                                     │
│                                                                                        │
│ Tag Bulk Operations:                                                                 │
│ - Merge tags: [Tag A ▼] + [Tag B ▼] -> [Merge]                                       │
│ - Replace tag: [Old Tag ▼] -> [New Tag ▼] -> [Replace]                               │
│ - Delete unused tags: [Scan] [Delete 5 unused]                                       │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Flagging System (Highly Detailed)

### 4.1 Flag Types

```typescript
enum FlagType {
  // Priority flags
  P0_CRITICAL = 'p0_critical',    // System-breaking issue
  P1_HIGH = 'p1_high',            // Important bug
  P2_MEDIUM = 'p2_medium',        // Should fix
  P3_LOW = 'p3_low',              // Nice to fix
  
  // Review flags
  REVIEW_NEEDED = 'review_needed',
  REVIEW_IN_PROGRESS = 'review_in_progress',
  REVIEW_COMPLETE = 'review_complete',
  
  // Quality flags
  FLAG_FALSE_POSITIVE = 'false_positive',
  FLAG_FALSE_NEGATIVE = 'false_negative',
  FLAG_MISCLASSIFIED = 'misclassified',
  FLAG_INCOMPLETE = 'incomplete',
  
  // Investigation flags
  INVESTIGATING = 'investigating',
  NEEDS_MORE_DATA = 'needs_more_data',
  REPRODUCIBLE = 'reproducible',
  CANNOT_REPRODUCE = 'cannot_reproduce',
}

interface Flag {
  id: string
  type: FlagType
  conversation_id: string
  created_by: string  // Developer username
  created_at: string
  updated_at: string
  reason: string  // Why was this flagged?
  notes: FlagNote[]
  status: 'open' | 'resolved' | 'wont_fix'
  resolved_by?: string
  resolved_at?: string
}

interface FlagNote {
  id: string
  flag_id: string
  author: string
  content: string
  created_at: string
}
```

### 4.2 Flag UI

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ FLAG DETAILS: abc123def456                                               [Close]       │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                        │
│ Flag Type: [P1 - High Priority ▼]                                                     │
│ Status: [OPEN]                                                                         │
│ Created: 2024-03-27 14:32:45 by dev_user                                              │
│                                                                                        │
│ Reason:                                                                                │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ Classification confidence dropped from 95% to 45% on this request. Need to        │ │
│ │ investigate what signals failed.                                                   │ │
│ │                                                                                    │ │
│ │                                                                                    │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ Related Tags: [low_confidence] [needs_review] [investigating] [+ Add]                 │
│                                                                                        │
│ Notes:                                                                                 │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ [dev_user] 2024-03-27 14:35:00                                                    │ │
│ │ Initial investigation shows URL pattern signal didn't match. Checking regex...    │ │
│ │                                                                                    │ │
│ ├────────────────────────────────────────────────────────────────────────────────────┤ │
│ │ [dev_user] 2024-03-27 14:40:00                                                    │ │
│ │ Found issue: regex doesn't handle new endpoint format. Fix in progress.           │ │
│ │                                                                                    │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ [Add Note] [Resolve Flag] [Change Priority] [Assign To...]                            │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

### 4.3 Flag Dashboard

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ FLAG DASHBOARD                                                                       │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│ Summary:                                                                               │
│ ┌────────────┬────────────┬────────────┬────────────┬────────────┬─────────────────┐  │
│ │ P0: 2      │ P1: 8      │ P2: 15     │ P3: 23     │ Open: 28   │ Resolved: 142   │  │
│ │ [View]     │ [View]     │ [View]     │ [View]     │ [View]     │ [View]          │  │
│ └────────────┴────────────┴────────────┴────────────┴────────────┴─────────────────┘  │
│                                                                                        │
│ Filter: [All Priorities▼] [Open▼] [All Types▼] [Assignee: All▼]                       │
│                                                                                        │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ Priority │ ID       │ Type           │ Reason                    │ Age    │ Assignee││
│ ├──────────┼──────────┼────────────────┼───────────────────────────┼────────┼─────────┤│
│ │ [P0]     │ abc123   │ false_positive │ Confidence mismatch        │ 2h     │ dev_a   ││
│ │ [P0]     │ def456   │ bug            │ Signal not firing          │ 4h     │ dev_b   ││
│ │ [P1]     │ ghi789   │ edge_case      │ Streaming format failed    │ 1d     │ unassigned││
│ │ [P1]     │ jkl012   │ misclassified  │ Provider detection wrong   │ 1d     │ dev_c   ││
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ Showing 28 of 170 flags  │  [Export CSV] [Bulk Update] [Bulk Assign]                  │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 5. Signal Inspection Panel

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ SIGNAL INSPECTION                                                                    │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│ Conversation: abc123def456  │  Provider: OpenAI  │  Confidence: 95%  │  Score: 95/100 │
│                                                                                        │
│ Signal Breakdown:                                                                      │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ [✓] URL Pattern Match                            │ Signal: url_pattern             │ │
│ │     Pattern: /v[0-9]+/chat/completions          │     Type: regex                 │ │
│ │     Matched: /v1/chat/completions               │     Weight: 20                  │ │
│ │     Score: +20                                  │     Fired: YES                  │ │
│ │                                                 │     Details:                    │ │
│ │                                                 │     The request URL matches the │ │
│ │                                                 │     standard OpenAI chat        │ │
│ │                                                 │     completion endpoint pattern.│ │
│ ├────────────────────────────────────────────────────────────────────────────────────┤ │
│ │ [✓] Request Body Structure                       │ Signal: request_body_structure  │ │
│ │     Expected: messages array                    │     Type: json_structure        │ │
│ │     Found: messages[1], model, temperature      │     Weight: 25                  │ │
│ │     Score: +25                                  │     Fired: YES                  │ │
│ ├────────────────────────────────────────────────────────────────────────────────────┤ │
│ │ [✓] Response Body Structure                      │ Signal: response_body_structure │ │
│ │     Expected: choices array                     │     Type: json_structure        │ │
│ │     Found: choices[1], usage, id                │     Weight: 25                  │ │
│ │     Score: +25                                  │     Fired: YES                  │ │
│ ├────────────────────────────────────────────────────────────────────────────────────┤ │
│ │ [✓] Headers Match                                │ Signal: headers_match           │ │
│ │     Expected: openai in headers                 │     Type: header_match          │ │
│ │     Found: "x-openai-trace-id"                  │     Weight: 10                  │ │
│ │     Score: +10                                  │     Fired: YES                  │ │
│ ├────────────────────────────────────────────────────────────────────────────────────┤ │
│ │ [✓] Model Field Pattern                          │ Signal: model_field_pattern     │ │
│ │     Pattern: gpt-[34]|davinci                   │     Type: regex                 │ │
│ │     Matched: gpt-4                              │     Weight: 15                  │ │
│ │     Score: +15                                  │     Fired: YES                  │ │
│ ├────────────────────────────────────────────────────────────────────────────────────┤ │
│ │ [ ] Streaming Format                             │ Signal: streaming_format        │ │
│ │     Expected: SSE data: prefix                  │     Type: format_match          │ │
│ │     Found: None (non-streaming response)        │     Weight: 5                   │ │
│ │     Score: +0                                   │     Fired: NO                   │ │
│ ├────────────────────────────────────────────────────────────────────────────────────┤ │
│ │ [ ] Error Format                                 │ Signal: error_format            │ │
│ │     Expected: error object                      │     Type: json_structure        │ │
│ │     Found: None (successful response)           │     Weight: 0                   │ │
│ │     Score: +0                                   │     Fired: NO                   │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ Total: 95/100 (6/8 signals fired)                                                     │
│ Classification: OpenAI (gpt-4)                                                        │
│                                                                                        │
│ [View Signal Definitions] [Edit Signal Weights] [Add Custom Signal]                   │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 6. Developer Notes System

```typescript
interface DeveloperNote {
  id: string
  conversation_id: string
  author: string
  content: string
  type: 'observation' | 'hypothesis' | 'finding' | 'action_item'
  visibility: 'private' | 'team' | 'public'
  created_at: string
  updated_at: string
  tags: string[]
  attachments: NoteAttachment[]
  related_flags: string[]
}

interface NoteAttachment {
  id: string
  type: 'screenshot' | 'log_snippet' | 'code_block' | 'file'
  content: string  // Base64 or file path
  filename?: string
}
```

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ DEVELOPER NOTES: abc123def456                                      │ [+ Add Note]      │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                        │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ [OBSERVATION] dev_user - 2024-03-27 14:32:45 [Private] [Edit] [Delete]            │ │
│ │                                                                                    │ │
│ │ Noticed that the confidence score dropped significantly on this request.          │ │
│ │ The URL pattern is correct but something in the signal detection is failing.      │ │
│ │                                                                                    │ │
│ │ Tags: [investigation] [confidence-issue]                                           │ │
│ │ Attachments: signal_debug.png                                                      │ │
│ │                                                                                    │ │
│ ├────────────────────────────────────────────────────────────────────────────────────┤ │
│ │ [HYPOTHESIS] dev_user - 2024-03-27 14:35:00 [Team] [Edit] [Delete]                │ │
│ │                                                                                    │ │
│ │ Hypothesis: The regex pattern in classifier.py:145 doesn't handle the new         │ │
│ │ endpoint format that OpenAI rolled out yesterday.                                 │ │
│ │                                                                                    │ │
│ │ Tags: [hypothesis] [regex-bug]                                                     │ │
│ │ Related Flags: flag_abc123                                                         │ │
│ │                                                                                    │ │
│ ├────────────────────────────────────────────────────────────────────────────────────┤ │
│ │ [FINDING] dev_user - 2024-03-27 14:40:00 [Team] [Edit] [Delete]                   │ │
│ │                                                                                    │ │
│ │ Confirmed: The regex pattern needs to be updated. Fix committed in PR #234.       │ │
│ │ Test coverage added in test_classifier.py:200                                     │ │
│ │                                                                                    │ │
│ │ Tags: [resolved] [bug-fix]                                                         │ │
│ │ Attachments: fix.diff                                                              │ │
│ │                                                                                    │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 7. Layout (Developer-Focused, High Density)

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ AITK DEV PANEL v3.0  │  CAPTURE: [RUNNING] PID:12345  │  PROXY: [OK]  │  WS: [OK]     │
├──────────────┬──────────────────────────────────────────────────────────────────────────┤
│              │                                                                          │
│ NAVIGATION   │  MAIN CONTENT AREA (Tabbed)                                             │
│              │                                                                          │
│ [Dashboard]  │  ┌────────────────────────────────────────────────────────────────────┐ │
│ [Network]    │  │ Tabs: [Network Inspector] [Conversations] [Signals] [Flags] [Tags]│ │
│ [Convs]      │  ├────────────────────────────────────────────────────────────────────┤ │
│ [Signals]    │  │                                                                    │ │
│ [Flags]      │  │  (Content changes based on selected tab)                          │ │
│ [Tags]       │  │                                                                    │ │
│ [Notes]      │  │  Network Inspector: Live traffic feed, request/response detail    │ │
│ [Settings]   │  │  Conversations: Filterable list with bulk operations              │ │
│ [Debug]      │  │  Signals: Signal breakdown and testing                            │ │
│              │  │  Flags: Flag management dashboard                                 │ │
│              │  │  Tags: Tag management and auto-rules                              │ │
│              │  │  Notes: Developer notes and observations                          │ │
│              │  │                                                                    │ │
│              │  └────────────────────────────────────────────────────────────────────┘ │
│              │                                                                          │
├──────────────┴──────────────────────────────────────────────────────────────────────────┤
│ BOTTOM PANEL (Collapsible)                                                             │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ Tabs: [Console] [WebSocket Events] [Error Log] [Performance]                      │ │
│ ├────────────────────────────────────────────────────────────────────────────────────┤ │
│ │ [INFO] 14:32:45.123  Request captured: POST api.openai.com/v1/chat/completions    │ │
│ │ [DEBUG]14:32:45.125  Signal analysis: 6/8 signals fired, score=95                 │ │
│ │ [INFO] 14:32:45.127  Classification: OpenAI/gpt-4 (confidence: 0.95)              │ │
│ │ [WARN] 14:32:44.890  Low confidence (0.45) for example.com                        │ │
│ │ [ERROR]14:32:43.456  Connection timeout: api.example.com                          │ │
│ │                                                                                    │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 8. Keyboard Shortcuts (Power User)

```typescript
const KEYBOARD_SHORTCUTS = {
  // Navigation
  'Cmd+1': 'Navigate to Dashboard',
  'Cmd+2': 'Navigate to Network Inspector',
  'Cmd+3': 'Navigate to Conversations',
  'Cmd+4': 'Navigate to Signals',
  'Cmd+5': 'Navigate to Flags',
  'Cmd+6': 'Navigate to Tags',
  'Cmd+7': 'Navigate to Notes',
  'Cmd+8': 'Navigate to Settings',
  'Cmd+9': 'Navigate to Debug Panel',
  
  // Actions
  'Cmd+S': 'Save current view/filters',
  'Cmd+R': 'Refresh current data',
  'Cmd+F': 'Focus search/filter input',
  'Cmd+E': 'Export selected items',
  'Cmd+D': 'Delete selected items',
  'Cmd+N': 'Create new (tag/flag/note)',
  
  // Selection
  'Shift+Click': 'Select range',
  'Cmd+Click': 'Toggle selection',
  'Cmd+A': 'Select all',
  'Escape': 'Clear selection',
  
  // View
  'Cmd+L': 'Toggle bottom panel',
  'Cmd+K': 'Toggle compact/comfortable density',
  'Cmd+H': 'Toggle history sidebar',
  
  // Debugging
  'Cmd+Shift+I': 'Open Redux DevTools',
  'Cmd+Shift+R': 'Hard refresh (clear cache)',
  'Cmd+Shift+L': 'Toggle request logging',
}
```

---

## 9. Extensibility Points

### 9.1 Plugin Architecture

```typescript
interface DevPanelPlugin {
  id: string
  name: string
  icon: React.ComponentType
  component: React.ComponentType<PluginProps>
  permissions: string[]
  config?: PluginConfig
}

// Example: Custom signal tester plugin
const SignalTesterPlugin: DevPanelPlugin = {
  id: 'signal-tester',
  name: 'Signal Tester',
  icon: TestTubeIcon,
  component: SignalTesterPanel,
  permissions: ['signals:read', 'signals:test'],
  config: {
    defaultPosition: 'sidebar',
    minWidth: 300,
    maxWidth: 600,
  },
}
```

### 9.2 Custom Views

```typescript
// Developers can register custom views
registerView({
  id: 'my-custom-view',
  name: 'My Custom Analysis',
  component: MyCustomAnalysis,
  dataRequirements: ['conversations', 'signals'],
  filters: {
    provider: 'openai',
    confidence_max: 0.5,
  },
})
```

### 9.3 Custom Exporters

```typescript
// Register custom export formats
registerExporter({
  format: 'markdown',
  name: 'Markdown Report',
  export: (conversations) => generateMarkdownReport(conversations),
})

registerExporter({
  format: 'jira',
  name: 'JIRA Issues',
  export: (flags) => createJiraIssues(flags),
})
```

---

## 10. State Schema (TypeScript)

```typescript
interface DevPanelState {
  // System state
  system: {
    capture: {
      status: 'running' | 'stopped' | 'starting' | 'stopping' | 'error'
      pid: number | null
      uptime_ms: number
      mode: 'proxy' | 'windivert'
    }
    proxy: {
      status: 'listening' | 'blocked' | 'not_running'
      port: number
      active_connections: number
      total_requests: number
      requests_per_second: number
    }
    certificate: {
      status: 'valid' | 'expired' | 'expiring_soon' | 'mismatch'
      expires_at: string
      hash_match: boolean
    }
    database: {
      size_mb: number
      conversation_count: number
      last_write_ms: number
      health: 'ok' | 'degraded' | 'error'
    }
    resources: {
      cpu_percent: number
      memory_mb: number
      disk_mb_free: number
      network_bytes_in: number
      network_bytes_out: number
    }
  }
  
  // Network traffic
  network: {
    requests: NetworkRequest[]
    filtered_request_ids: string[]
    selected_request_id: string | null
    filters: NetworkFilters
    auto_scroll: boolean
    paused: boolean
  }
  
  // Conversations
  conversations: {
    items: Conversation[]
    filtered_ids: string[]
    selected_ids: string[]
    filters: ConversationFilters
    pagination: PaginationState
  }
  
  // Tags
  tags: {
    items: Tag[]
    auto_rules: AutoApplyRule[]
    selected_ids: string[]
  }
  
  // Flags
  flags: {
    items: Flag[]
    filtered_ids: string[]
    selected_ids: string[]
    filters: FlagFilters
  }
  
  // Notes
  notes: {
    items: DeveloperNote[]
    filtered_ids: string[]
    selected_ids: string[]
  }
  
  // UI state
  ui: {
    active_panel: string
    bottom_panel_open: boolean
    bottom_panel_tab: string
    density: 'compact' | 'comfortable'
    theme: 'dark' | 'light'
    sidebar_width: number
    bottom_panel_height: number
  }
  
  // Debug state
  debug: {
    request_logging: boolean
    websocket_logging: boolean
    state_logging: boolean
    performance_monitoring: boolean
  }
}
```

---

## 11. Summary

This development admin panel provides:

**Full Visibility:**
- Real-time system state monitoring
- Live network traffic inspection
- Complete request/response details
- Signal breakdown and analysis
- Performance metrics

**Extensibility:**
- Plugin architecture
- Custom view registration
- Custom exporters
- Configurable layouts
- Keyboard shortcuts

**Detailed Tagging:**
- Category-based tags
- Auto-apply rules
- Tag management UI
- Bulk operations
- Usage tracking

**Detailed Flagging:**
- Priority-based flags
- Flag lifecycle management
- Notes and discussions
- Assignment tracking
- Resolution workflow

**Developer-Focused:**
- High-density UI
- Keyboard-driven workflow
- No consumer polish
- Maximum information density
- Debug-first design

**Next Step:** Implement the React + Vite project structure and begin with core panels.
