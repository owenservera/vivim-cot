# AITK Tagging and Flagging System - Detailed Specification

## Overview

This document specifies the comprehensive tagging and flagging system for the AITK development admin panel. This is a **developer-first** system designed for debugging, investigation, and quality tracking.

---

## Part 1: Tagging System

### 1.1 Tag Data Model

```typescript
type TagCategory = 
  | 'confidence'      // Confidence level indicators
  | 'quality'         // Data quality issues
  | 'classification'  // Classification-related
  | 'provider'        // Provider-specific
  | 'model'           // Model-specific
  | 'edge_case'       // Edge cases
  | 'debugging'       // Debug session markers
  | 'testing'         // Test case markers
  | 'custom'          // User-defined

type TagColor = string // Hex color code

interface Tag {
  // Core identity
  id: string                    // UUID
  name: string                  // Display name (unique within category)
  slug: string                  // URL-safe identifier
  category: TagCategory         // Categorization
  color: TagColor               // Hex color for UI
  
  // Metadata
  description: string           // What this tag means
  created_by: string            // Developer who created it
  created_at: string            // ISO timestamp
  updated_at: string            // ISO timestamp
  
  // Usage tracking
  usage_count: number           // How many conversations have this tag
  auto_applied_count: number    // How many times auto-applied
  manually_applied_count: number // How many times manually applied
  
  // Auto-apply configuration
  auto_apply_enabled: boolean   // Is auto-apply active?
  auto_apply_rules: AutoApplyRule[]  // Rules for auto-application
  
  // Visibility
  visibility: 'private' | 'team' | 'public'
  is_system: boolean            // Built-in system tag (cannot delete)
  is_hidden: boolean            // Hidden from normal UI
}

interface AutoApplyRule {
  id: string
  tag_id: string
  priority: number              // Higher = runs first
  condition: string             // Expression language (see below)
  condition_parsed: ConditionAST // Parsed condition
  enabled: boolean
  created_at: string
  last_triggered_at: string | null
  trigger_count: number         // How many times this rule fired
}
```

### 1.2 Condition Expression Language

```typescript
// Condition types for auto-apply rules
type ConditionType = 
  | 'comparison'      // value operator value
  | 'logical'         // AND, OR, NOT
  | 'function'        // contains(), matches(), exists()
  | 'literal'         // true, false, numbers, strings

interface ConditionAST {
  type: ConditionType
  // ... type-specific fields
}

// Supported operators
type ComparisonOperator = 
  | 'eq' | 'neq'     // Equal, not equal
  | 'gt' | 'gte'     // Greater than, >=
  | 'lt' | 'lte'     // Less than, <=
  | 'in' | 'not_in'  // In array, not in array
  | 'contains'       // String contains
  | 'matches'        // Regex match

// Available fields for conditions
const AVAILABLE_FIELDS = {
  // Conversation fields
  'conversation.provider': string,
  'conversation.model': string,
  'conversation.host': string,
  'conversation.confidence': number,      // 0-1
  'conversation.is_streaming': boolean,
  'conversation.response_status': number,
  'conversation.prompt_length': number,
  'conversation.response_length': number,
  'conversation.duration_ms': number,
  'conversation.tokens_total': number,
  
  // Signal fields
  'signals.total': number,                // Total signals checked
  'signals.matched': number,              // Signals that fired
  'signals.score': number,                // Total score
  'signals.ratio': number,                // matched / total
  
  // Time fields
  'time.hour': number,                    // 0-23
  'time.day_of_week': number,             // 0-6
  'time.is_business_hours': boolean,
  
  // Classification fields
  'classification.provider': string,
  'classification.model': string,
  'classification.is_known_provider': boolean,
  'classification.is_confident': boolean, // confidence >= 0.8
}

// Example conditions
const EXAMPLE_CONDITIONS = `
// Confidence-based
confidence < 0.5
confidence >= 0.9
confidence >= 0.5 AND confidence < 0.9

// Provider-specific
provider == 'openai'
provider == 'anthropic' OR provider == 'claude'
provider IN ['google', 'deepseek', 'mistral']

// Signal-based
signals.matched < signals.total * 0.5
signals.ratio < 0.6
signals.score < 50

// Response status
response_status >= 400
response_status == 429  // Rate limited

// Model-specific
model == 'gpt-4'
model MATCHES 'gpt-.*'
model CONTAINS 'turbo'

// Time-based
time.hour >= 9 AND time.hour < 17
time.is_business_hours == true

// Composite
confidence < 0.5 AND provider == 'unknown'
response_status >= 400 OR signals.matched == 0
`
```

### 1.3 Built-in System Tags

```typescript
const SYSTEM_TAGS: Omit<Tag, 'id' | 'created_at' | 'updated_at'>[] = [
  // Confidence tags (auto-applied)
  {
    name: 'conf:very-low',
    slug: 'conf-very-low',
    category: 'confidence',
    color: '#dc2626',  // Red
    description: 'Confidence below 30%',
    auto_apply_enabled: true,
    auto_apply_rules: [{ condition: 'confidence < 0.3' }],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  {
    name: 'conf:low',
    slug: 'conf-low',
    category: 'confidence',
    color: '#ea580c',  // Orange
    description: 'Confidence 30-50%',
    auto_apply_enabled: true,
    auto_apply_rules: [{ condition: 'confidence >= 0.3 AND confidence < 0.5' }],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  {
    name: 'conf:medium',
    slug: 'conf-medium',
    category: 'confidence',
    color: '#ca8a04',  // Yellow
    description: 'Confidence 50-70%',
    auto_apply_enabled: true,
    auto_apply_rules: [{ condition: 'confidence >= 0.5 AND confidence < 0.7' }],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  {
    name: 'conf:high',
    slug: 'conf-high',
    category: 'confidence',
    color: '#16a34a',  // Green
    description: 'Confidence 70-90%',
    auto_apply_enabled: true,
    auto_apply_rules: [{ condition: 'confidence >= 0.7 AND confidence < 0.9' }],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  {
    name: 'conf:very-high',
    slug: 'conf-very-high',
    category: 'confidence',
    color: '#15803d',  // Dark green
    description: 'Confidence 90%+',
    auto_apply_enabled: true,
    auto_apply_rules: [{ condition: 'confidence >= 0.9' }],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  
  // Quality tags
  {
    name: 'quality:false-positive',
    slug: 'quality-false-positive',
    category: 'quality',
    color: '#dc2626',
    description: 'Incorrectly classified as AI traffic',
    auto_apply_enabled: false,
    auto_apply_rules: [],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  {
    name: 'quality:false-negative',
    slug: 'quality-false-negative',
    category: 'quality',
    color: '#dc2626',
    description: 'Failed to detect AI traffic',
    auto_apply_enabled: false,
    auto_apply_rules: [],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  {
    name: 'quality:misclassified',
    slug: 'quality-misclassified',
    category: 'quality',
    color: '#ea580c',
    description: 'Wrong provider or model detected',
    auto_apply_enabled: false,
    auto_apply_rules: [],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  {
    name: 'quality:partial-match',
    slug: 'quality-partial-match',
    category: 'quality',
    color: '#ca8a04',
    description: 'Less than 50% signals matched',
    auto_apply_enabled: true,
    auto_apply_rules: [{ condition: 'signals.matched < signals.total * 0.5' }],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  
  // Edge case tags
  {
    name: 'edge:streaming',
    slug: 'edge-streaming',
    category: 'edge_case',
    color: '#0891b2',
    description: 'Streaming response (SSE)',
    auto_apply_enabled: true,
    auto_apply_rules: [{ condition: 'conversation.is_streaming == true' }],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  {
    name: 'edge:error-response',
    slug: 'edge-error-response',
    category: 'edge_case',
    color: '#dc2626',
    description: 'Error response (4xx or 5xx)',
    auto_apply_enabled: true,
    auto_apply_rules: [{ condition: 'conversation.response_status >= 400' }],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  {
    name: 'edge:rate-limited',
    slug: 'edge-rate-limited',
    category: 'edge_case',
    color: '#ea580c',
    description: 'Rate limited (429)',
    auto_apply_enabled: true,
    auto_apply_rules: [{ condition: 'conversation.response_status == 429' }],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  {
    name: 'edge:timeout',
    slug: 'edge-timeout',
    category: 'edge_case',
    color: '#ea580c',
    description: 'Request timeout (>30s)',
    auto_apply_enabled: true,
    auto_apply_rules: [{ condition: 'conversation.duration_ms > 30000' }],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  
  // Provider tags (auto-applied based on classification)
  {
    name: 'provider:openai',
    slug: 'provider-openai',
    category: 'provider',
    color: '#10b981',
    description: 'OpenAI API',
    auto_apply_enabled: true,
    auto_apply_rules: [{ condition: 'conversation.provider == "openai"' }],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  {
    name: 'provider:anthropic',
    slug: 'provider-anthropic',
    category: 'provider',
    color: '#d97706',
    description: 'Anthropic API',
    auto_apply_enabled: true,
    auto_apply_rules: [{ condition: 'conversation.provider == "anthropic"' }],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  {
    name: 'provider:google',
    slug: 'provider-google',
    category: 'provider',
    color: '#3b82f6',
    description: 'Google AI',
    auto_apply_enabled: true,
    auto_apply_rules: [{ condition: 'conversation.provider == "google"' }],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  
  // Debugging tags
  {
    name: 'debug:needs-review',
    slug: 'debug-needs-review',
    category: 'debugging',
    color: '#db2777',
    description: 'Needs developer review',
    auto_apply_enabled: false,
    auto_apply_rules: [],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  {
    name: 'debug:investigating',
    slug: 'debug-investigating',
    category: 'debugging',
    color: '#db2777',
    description: 'Currently being investigated',
    auto_apply_enabled: false,
    auto_apply_rules: [],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
  {
    name: 'debug:resolved',
    slug: 'debug-resolved',
    category: 'debugging',
    color: '#16a34a',
    description: 'Issue resolved',
    auto_apply_enabled: false,
    auto_apply_rules: [],
    visibility: 'public',
    is_system: true,
    is_hidden: false,
    usage_count: 0,
    auto_applied_count: 0,
    manually_applied_count: 0,
    created_by: 'system',
  },
]
```

### 1.4 Tag Application Rules

```typescript
// Tag application is idempotent - applying same tag twice is a no-op
interface TagApplication {
  id: string
  conversation_id: string
  tag_id: string
  applied_by: string          // 'auto' or developer username
  applied_at: string
  application_reason: string  // Auto: rule name, Manual: developer note
  is_auto_applied: boolean
  auto_rule_id?: string       // If auto-applied, which rule
}

// Tag removal rules
interface TagRemoval {
  id: string
  conversation_id: string
  tag_id: string
  removed_by: string
  removed_at: string
  removal_reason: 'manual' | 'auto_expired' | 'rule_changed'
  note?: string
}

// Auto-apply execution order:
// 1. High priority rules (priority >= 100)
// 2. Medium priority rules (50-99)
// 3. Low priority rules (< 50)
// 4. Manual tags are preserved (cannot be auto-removed)
```

### 1.5 Tag Management UI

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ TAG MANAGEMENT                                                                       │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│ [+ Create Tag]  [Import Tags] [Export Tags] [Manage Auto-Rules]                       │
│                                                                                        │
│ Search: [________________]  Category: [All▼]  Visibility: [All▼]  System: [Show]      │
│                                                                                        │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ Tag Name          │ Category    │ Color  │ Usage │ Auto  │ Visibility │ Actions  │ │
│ ├───────────────────┼─────────────┼────────┼───────┼───────┼────────────┼──────────┤ │
│ │ [●] conf:low      │ confidence  │ #ea580c│  234  │  ON   │ public     │ [─] [edit]││
│ │ [●] conf:high     │ confidence  │ #16a34a│  567  │  ON   │ public     │ [─] [edit]││
│ │ [●] false-pos     │ quality     │ #dc2626│   12  │  OFF  │ public     │ [─] [edit]││
│ │ [●] streaming     │ edge_case   │ #0891b2│   89  │  ON   │ public     │ [─] [edit]││
│ │ [●] needs-review  │ debugging   │ #db2777│   45  │  OFF  │ public     │ [─] [edit]││
│ │ [●] my-custom     │ custom      │ #8b5cf6│    3  │  OFF  │ private    │ [X] [edit]││
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ Selected: conf:low, conf:high  │  Bulk Actions: [Merge] [Change Visibility] [Delete]  │
│                                                                                        │
│ Auto-Apply Rules Summary:                                                              │
│ - 5 system tags with auto-apply enabled                                               │
│ - 12 custom rules defined                                                             │
│ - Last rule execution: 2024-03-27 14:32:45 (2s ago)                                   │
│ - Rules evaluated: 1,234 total, 567 matched                                           │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Part 2: Flagging System

### 2.1 Flag Data Model

```typescript
enum FlagPriority {
  P0_CRITICAL = 'p0',    // System-breaking, drop everything
  P1_HIGH = 'p1',        // Important, fix soon
  P2_MEDIUM = 'p2',      // Should fix, not urgent
  P3_LOW = 'p3',         // Nice to have
}

enum FlagType {
  // Quality issues
  FALSE_POSITIVE = 'false_positive',
  FALSE_NEGATIVE = 'false_negative',
  MISCLASSIFIED = 'misclassified',
  INCOMPLETE_DATA = 'incomplete_data',
  CORRUPTED = 'corrupted',
  
  // Classification issues
  WRONG_PROVIDER = 'wrong_provider',
  WRONG_MODEL = 'wrong_model',
  LOW_CONFIDENCE = 'low_confidence',
  SIGNAL_FAILURE = 'signal_failure',
  
  // System issues
  BUG = 'bug',
  REGRESSION = 'regression',
  PERFORMANCE = 'performance',
  EDGE_CASE = 'edge_case',
  
  // Investigation
  NEEDS_INVESTIGATION = 'needs_investigation',
  NEEDS_MORE_DATA = 'needs_more_data',
  AWAITING_FIX = 'awaiting_fix',
}

enum FlagStatus {
  OPEN = 'open',
  IN_PROGRESS = 'in_progress',
  AWAITING_REVIEW = 'awaiting_review',
  RESOLVED = 'resolved',
  WONT_FIX = 'wont_fix',
  DUPLICATE = 'duplicate',
}

interface Flag {
  // Identity
  id: string                    // UUID
  conversation_id: string       // Related conversation
  number: number                // Human-readable flag number (auto-increment)
  
  // Classification
  priority: FlagPriority
  type: FlagType
  status: FlagStatus
  
  // Content
  title: string                 // Short summary
  description: string           // Detailed description
  steps_to_reproduce?: string   // For bugs
  expected_behavior?: string    // For bugs
  actual_behavior?: string      // For bugs
  
  // Assignment
  created_by: string            // Developer username
  assigned_to?: string          // Developer username
  reviewed_by?: string          // Developer username
  
  // Timestamps
  created_at: string            // ISO timestamp
  updated_at: string            // ISO timestamp
  resolved_at?: string          // ISO timestamp
  
  // Resolution
  resolution?: string           // How was this resolved?
  root_cause?: string           // Root cause analysis
  
  // Relations
  related_flags: string[]       // Related flag IDs
  related_tags: string[]        // Related tag IDs
  parent_flag_id?: string       // For sub-issues
  duplicate_of_id?: string      // If duplicate
  
  // Tracking
  time_spent_minutes: number    // Time spent investigating
  comment_count: number         // Number of comments
  attachment_count: number      // Number of attachments
}

interface FlagComment {
  id: string
  flag_id: string
  author: string
  content: string               // Markdown supported
  created_at: string
  updated_at: string
  is_edited: boolean
  mentions: string[]            // @username mentions
  attachments: FlagAttachment[]
}

interface FlagAttachment {
  id: string
  flag_id: string
  type: 'screenshot' | 'log' | 'code' | 'file' | 'link'
  filename?: string
  content_type?: string
  size_bytes?: number
  url: string                   // Data URL or file path
  thumbnail_url?: string
  created_at: string
  created_by: string
}

interface FlagHistory {
  id: string
  flag_id: string
  changed_by: string
  changed_at: string
  changes: FlagChange[]
}

interface FlagChange {
  field: string
  old_value: any
  new_value: any
  change_type: 'modified' | 'comment_added' | 'attachment_added' | 'status_changed'
}
```

### 2.2 Flag Workflow

```typescript
// Valid status transitions
const STATUS_TRANSITIONS: Record<FlagStatus, FlagStatus[]> = {
  [FlagStatus.OPEN]: [
    FlagStatus.IN_PROGRESS,
    FlagStatus.AWAITING_REVIEW,
    FlagStatus.RESOLVED,
    FlagStatus.WONT_FIX,
    FlagStatus.DUPLICATE,
  ],
  [FlagStatus.IN_PROGRESS]: [
    FlagStatus.OPEN,
    FlagStatus.AWAITING_REVIEW,
    FlagStatus.RESOLVED,
    FlagStatus.WONT_FIX,
  ],
  [FlagStatus.AWAITING_REVIEW]: [
    FlagStatus.OPEN,
    FlagStatus.IN_PROGRESS,
    FlagStatus.RESOLVED,
    FlagStatus.WONT_FIX,
  ],
  [FlagStatus.RESOLVED]: [
    FlagStatus.OPEN,  // Reopen
  ],
  [FlagStatus.WONT_FIX]: [
    FlagStatus.OPEN,  // Reopen
  ],
  [FlagStatus.DUPLICATE]: [
    FlagStatus.OPEN,  // Reopen
  ],
}

// Priority escalation rules
const ESCALATION_RULES = [
  {
    // P0 flags auto-escalate if not acknowledged in 1 hour
    condition: 'priority == "p0" AND status == "open" AND age_hours > 1',
    action: 'notify_team',
    message: 'P0 flag unacknowledged for 1 hour',
  },
  {
    // P1 flags auto-escalate if not resolved in 24 hours
    condition: 'priority == "p1" AND status IN ["open", "in_progress"] AND age_hours > 24',
    action: 'notify_lead',
    message: 'P1 flag unresolved for 24 hours',
  },
  {
    // P2 flags auto-escalate if not resolved in 7 days
    condition: 'priority == "p2" AND status IN ["open", "in_progress"] AND age_days > 7',
    action: 'notify_team',
    message: 'P2 flag unresolved for 7 days',
  },
]
```

### 2.3 Flag Creation UI

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ CREATE NEW FLAG                                                              [Cancel]  │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                        │
│ Title: *                                                                               │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ Classification confidence dropped from 95% to 45%                                  │ │
│ │                                                                                    │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ Type: * [Quality Issue▼]  Priority: * [P1 - High▼]                                    │
│                                                                                        │
│ Conversation: abc123def456  │  Provider: OpenAI  │  Model: gpt-4                      │
│                                                                                        │
│ Description: *                                                                         │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ The classification confidence for this request dropped significantly compared     │ │
│ │ to similar requests. Initial investigation shows:                                 │ │
│ │                                                                                   │ │
│ │ - Previous similar requests: 95% confidence                                       │ │
│ │ - This request: 45% confidence                                                    │ │
│ │ - Signals fired: 5/8 (normally 7/8)                                               │ │
│ │                                                                                   │ │
│ │ The URL pattern signal and model field signal both failed to match.              │ │
│ │ Need to investigate if there's a new endpoint format or model variant.           │ │
│ │                                                                                   │ │
│ │                                                                                   │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ Tags: [low_confidence] [needs_investigation] [+ Add]                                  │
│                                                                                        │
│ Assign to: [Unassigned▼]                                                              │
│                                                                                        │
│ Attachments:                                                                           │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ [📎 Drop files here or click to upload]                                            │ │
│ │                                                                                    │ │
│ │ Supported: screenshots, logs, code snippets, any file                             │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ [Create Flag]                                                                          │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

### 2.4 Flag Detail UI

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ FLAG #42: Classification confidence anomaly                                [Edit] [X]  │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                        │
│ Status: [OPEN ▼]  Priority: [P1 - High▼]  Type: [Low Confidence▼]                     │
│ Created: 2024-03-27 14:32:45 by dev_user  │  Assigned to: [unassigned▼]               │
│                                                                                        │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ Related Conversation                                                               │ │
│ │ ID: abc123def456  │  Provider: OpenAI  │  Model: gpt-4  │  Confidence: 45%       │ │
│ │ [View Details] [View Request] [View Signals]                                      │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ Tags: [low_confidence] [needs_investigation] [signal_failure] [+ Add]                 │
│                                                                                        │
│ Description:                                                                           │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ The classification confidence for this request dropped significantly compared     │ │
│ │ to similar requests. Initial investigation shows:                                 │ │
│ │                                                                                   │ │
│ │ - Previous similar requests: 95% confidence                                       │ │
│ │ - This request: 45% confidence                                                    │ │
│ │ - Signals fired: 5/8 (normally 7/8)                                               │ │
│ │                                                                                   │ │
│ │ The URL pattern signal and model field signal both failed to match.              │ │
│ │ Need to investigate if there's a new endpoint format or model variant.           │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ Attachments (2):                                                                       │
│ ┌──────────────────┐ ┌──────────────────┐                                             │ │
│ │ 📄 signal_log.txt│ │ 🖼  debug_screenshot│                                            │ │
│ │   2.3 KB         │ │   234 KB         │                                             │ │
│ │ [Download]       │ │ [Download]       │                                             │ │
│ └──────────────────┘ └──────────────────┘                                             │ │
│                                                                                        │
│ Activity (5 comments):                                                                 │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ [dev_user] 2024-03-27 14:35:00  [Edit] [Delete]                                   │ │
│ │                                                                                    │ │
│ │ Initial investigation shows the URL pattern regex doesn't match the new           │ │
│ │ endpoint format. Checking classifier.py:145...                                    │ │
│ │                                                                                    │ │
│ │ Attachments: regex_test_results.txt                                               │ │
│ │                                                                                    │ │
│ ├────────────────────────────────────────────────────────────────────────────────────┤ │
│ │ [dev_user] 2024-03-27 14:40:00  [Edit] [Delete]                                   │ │
│ │                                                                                    │ │
│ │ Found it! OpenAI rolled out a new endpoint format:                                │ │
│ │ Old: /v1/chat/completions                                                         │ │
│ │ New: /v1/chat/completions/beta                                                    │ │
│ │                                                                                    │ │
│ │ The regex pattern needs to be updated to handle both formats.                     │ │
│ │                                                                                    │ │
│ ├────────────────────────────────────────────────────────────────────────────────────┤ │
│ │ [dev_user] 2024-03-27 14:45:00  [Edit] [Delete]                                   │ │
│ │                                                                                    │ │
│ │ Fix committed in PR #234. Test coverage added.                                    │ │
│ │                                                                                    │ │
│ │ [Change status to: In Progress ▼]                                                 │ │
│ │                                                                                    │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ [Add Comment] [Resolve Flag] [Change Priority] [Assign] [Link Related]                │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

### 2.5 Flag Dashboard

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│ FLAG DASHBOARD                                                                       │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                        │
│ Summary (Last 30 Days):                                                                │
│ ┌───────────┬───────────┬───────────┬───────────┬───────────┬───────────┬───────────┐ │
│ │ Total     │ Open      │ In Prog   │ Resolved  │ Avg Time  │ Reopened  │ Overdue   │ │
│ │ 170       │ 28        │ 12        │ 142       │ 4.2h      │ 3         │ 5         │ │
│ │ [trend↑]  │ [trend↓]  │ [trend→]  │ [trend↑]  │ [trend↓]  │ [trend→]  │ [trend↑]  │ │
│ └───────────┴───────────┴───────────┴───────────┴───────────┴───────────┴───────────┘ │
│                                                                                        │
│ By Priority:                                                                           │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ P0: 2  ████████░░░░░░░░░░░░░░░░░░░░░░░░░░  [View]                                  │ │
│ │ P1: 8  ████████████████████████████░░░░░░  [View]                                  │ │
│ │ P2: 15 ██████████████████████████████████  [View]                                  │ │
│ │ P3: 23 ██████████████████████████████████  [View]                                  │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ By Type:                                                                               │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ Low Confidence:    45  ██████████████████████████████████                          │ │
│ │ False Positive:    12  ██████████                                                  │ │
│ │ Signal Failure:    23  ███████████████████                                         │ │
│ │ Bug:               8   ███████                                                     │ │
│ │ Edge Case:         15  ████████████                                                │ │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ Filters:                                                                               │
│ Priority: [x] P0 [x] P1 [x] P2 [x] P3  │  Status: [x] Open [x] In Progress [ ] Done  │
│ Type: [All▼]  Assignee: [All▼]  Created: [Last 30 days▼]  Tags: [_____▼]             │
│                                                                                        │
│ ┌────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ #  │ Priority │ Title                      │ Type           │ Assignee │ Age  │   │
│ ├────┼──────────┼────────────────────────────┼────────────────┼──────────┼──────┼   │
│ │ 42 │ [P1]     │ Classification confidence..│ Low Confidence │ unassigned│ 2h   │   │
│ │ 41 │ [P0]     │ Signal not firing for...   │ Signal Failure │ dev_a     │ 4h   │   │
│ │ 40 │ [P2]     │ Edge case: new streaming.. │ Edge Case      │ dev_b     │ 1d   │   │
│ │ 39 │ [P1]     │ Wrong provider detected    │ Misclassified  │ dev_c     │ 1d   │   │
│ └────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                        │
│ Showing 28 of 170 flags  │  [Export CSV] [Bulk Update] [Bulk Assign] [Merge Selected] │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Part 3: Database Schema

```sql
-- Tags table
CREATE TABLE IF NOT EXISTS tags (
    id TEXT PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    slug TEXT UNIQUE NOT NULL,
    category TEXT NOT NULL,
    color TEXT NOT NULL,
    description TEXT,
    created_by TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    visibility TEXT DEFAULT 'public',
    is_system INTEGER DEFAULT 0,
    is_hidden INTEGER DEFAULT 0,
    auto_apply_enabled INTEGER DEFAULT 0,
    usage_count INTEGER DEFAULT 0,
    auto_applied_count INTEGER DEFAULT 0,
    manually_applied_count INTEGER DEFAULT 0
);

-- Auto-apply rules
CREATE TABLE IF NOT EXISTS tag_auto_rules (
    id TEXT PRIMARY KEY,
    tag_id TEXT NOT NULL,
    priority INTEGER DEFAULT 50,
    condition TEXT NOT NULL,
    enabled INTEGER DEFAULT 1,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    last_triggered_at TEXT,
    trigger_count INTEGER DEFAULT 0,
    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
);

-- Conversation tags (many-to-many)
CREATE TABLE IF NOT EXISTS conversation_tags (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    tag_id TEXT NOT NULL,
    applied_by TEXT NOT NULL,
    applied_at TEXT DEFAULT CURRENT_TIMESTAMP,
    application_reason TEXT,
    is_auto_applied INTEGER DEFAULT 0,
    auto_rule_id TEXT,
    removed_at TEXT,
    removal_reason TEXT,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE,
    FOREIGN KEY (auto_rule_id) REFERENCES tag_auto_rules(id) ON DELETE SET NULL,
    UNIQUE(conversation_id, tag_id)
);

-- Flags table
CREATE TABLE IF NOT EXISTS flags (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    number INTEGER UNIQUE NOT NULL,
    priority TEXT NOT NULL,
    type TEXT NOT NULL,
    status TEXT DEFAULT 'open',
    title TEXT NOT NULL,
    description TEXT,
    steps_to_reproduce TEXT,
    expected_behavior TEXT,
    actual_behavior TEXT,
    created_by TEXT NOT NULL,
    assigned_to TEXT,
    reviewed_by TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    resolved_at TEXT,
    resolution TEXT,
    root_cause TEXT,
    parent_flag_id TEXT,
    duplicate_of_id TEXT,
    time_spent_minutes INTEGER DEFAULT 0,
    comment_count INTEGER DEFAULT 0,
    attachment_count INTEGER DEFAULT 0,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES users(username) ON DELETE CASCADE,
    FOREIGN KEY (assigned_to) REFERENCES users(username) ON DELETE SET NULL,
    FOREIGN KEY (parent_flag_id) REFERENCES flags(id) ON DELETE SET NULL,
    FOREIGN KEY (duplicate_of_id) REFERENCES flags(id) ON DELETE SET NULL
);

-- Flag comments
CREATE TABLE IF NOT EXISTS flag_comments (
    id TEXT PRIMARY KEY,
    flag_id TEXT NOT NULL,
    author TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    is_edited INTEGER DEFAULT 0,
    mentions TEXT DEFAULT '[]',  -- JSON array
    FOREIGN KEY (flag_id) REFERENCES flags(id) ON DELETE CASCADE,
    FOREIGN KEY (author) REFERENCES users(username) ON DELETE CASCADE
);

-- Flag attachments
CREATE TABLE IF NOT EXISTS flag_attachments (
    id TEXT PRIMARY KEY,
    flag_id TEXT NOT NULL,
    type TEXT NOT NULL,
    filename TEXT,
    content_type TEXT,
    size_bytes INTEGER,
    url TEXT NOT NULL,
    thumbnail_url TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by TEXT NOT NULL,
    FOREIGN KEY (flag_id) REFERENCES flags(id) ON DELETE CASCADE,
    FOREIGN KEY (created_by) REFERENCES users(username) ON DELETE CASCADE
);

-- Flag history (audit log)
CREATE TABLE IF NOT EXISTS flag_history (
    id TEXT PRIMARY KEY,
    flag_id TEXT NOT NULL,
    changed_by TEXT NOT NULL,
    changed_at TEXT DEFAULT CURRENT_TIMESTAMP,
    changes TEXT NOT NULL,  -- JSON array of FlagChange
    FOREIGN KEY (flag_id) REFERENCES flags(id) ON DELETE CASCADE
);

-- Flag relations (many-to-many for related flags)
CREATE TABLE IF NOT EXISTS flag_relations (
    id TEXT PRIMARY KEY,
    flag_id TEXT NOT NULL,
    related_flag_id TEXT NOT NULL,
    relation_type TEXT NOT NULL,  -- 'related', 'blocks', 'blocked_by', 'duplicate'
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by TEXT NOT NULL,
    FOREIGN KEY (flag_id) REFERENCES flags(id) ON DELETE CASCADE,
    FOREIGN KEY (related_flag_id) REFERENCES flags(id) ON DELETE CASCADE,
    UNIQUE(flag_id, related_flag_id)
);

-- Flag tags (many-to-many)
CREATE TABLE IF NOT EXISTS flag_tags (
    id TEXT PRIMARY KEY,
    flag_id TEXT NOT NULL,
    tag_id TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    created_by TEXT NOT NULL,
    FOREIGN KEY (flag_id) REFERENCES flags(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE,
    UNIQUE(flag_id, tag_id)
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_conversation_tags ON conversation_tags(conversation_id);
CREATE INDEX IF NOT EXISTS idx_tags_category ON tags(category);
CREATE INDEX IF NOT EXISTS idx_flags_status ON flags(status);
CREATE INDEX IF NOT EXISTS idx_flags_priority ON flags(priority);
CREATE INDEX IF NOT EXISTS idx_flags_assigned_to ON flags(assigned_to);
CREATE INDEX IF NOT EXISTS idx_flags_created_at ON flags(created_at);
CREATE INDEX IF NOT EXISTS idx_flag_comments_flag_id ON flag_comments(flag_id);
```

---

## Part 4: API Endpoints

```typescript
// Tags
GET    /api/tags                          // List all tags
POST   /api/tags                          // Create tag
GET    /api/tags/:id                      // Get tag details
PUT    /api/tags/:id                      // Update tag
DELETE /api/tags/:id                      // Delete tag
POST   /api/tags/:id/enable-auto-apply    // Enable auto-apply
POST   /api/tags/:id/disable-auto-apply   // Disable auto-apply
GET    /api/tags/:id/usage                // Get usage statistics
POST   /api/tags/bulk-delete              // Bulk delete tags
POST   /api/tags/merge                    // Merge tags

// Tag auto-rules
GET    /api/tags/auto-rules               // List all auto-rules
POST   /api/tags/auto-rules               // Create auto-rule
PUT    /api/tags/auto-rules/:id           // Update auto-rule
DELETE /api/tags/auto-rules/:id           // Delete auto-rule
POST   /api/tags/auto-rules/evaluate      // Manually trigger evaluation

// Conversation tags
POST   /api/conversations/:id/tags        // Add tag to conversation
DELETE /api/conversations/:id/tags/:tagId // Remove tag from conversation
GET    /api/conversations/:id/tags        // Get all tags for conversation
POST   /api/conversations/tags/bulk-add   // Bulk add tags
POST   /api/conversations/tags/bulk-remove// Bulk remove tags

// Flags
GET    /api/flags                         // List flags (with filters)
POST   /api/flags                         // Create flag
GET    /api/flags/:id                     // Get flag details
PUT    /api/flags/:id                     // Update flag
DELETE /api/flags/:id                     // Delete flag
POST   /api/flags/:id/assign              // Assign flag
POST   /api/flags/:id/status              // Change status
POST   /api/flags/:id/priority            // Change priority
POST   /api/flags/:id/resolve             // Resolve flag
POST   /api/flags/:id/reopen              // Reopen flag
POST   /api/flags/bulk-update             // Bulk update flags
POST   /api/flags/bulk-assign             // Bulk assign flags
POST   /api/flags/merge                   // Merge flags

// Flag comments
GET    /api/flags/:id/comments            // Get comments
POST   /api/flags/:id/comments            // Add comment
PUT    /api/flags/:id/comments/:commentId // Edit comment
DELETE /api/flags/:id/comments/:commentId // Delete comment

// Flag attachments
GET    /api/flags/:id/attachments         // Get attachments
POST   /api/flags/:id/attachments         // Upload attachment
DELETE /api/flags/:id/attachments/:id     // Delete attachment
GET    /api/attachments/:id/download      // Download attachment

// Flag history
GET    /api/flags/:id/history             // Get change history

// Flag relations
GET    /api/flags/:id/relations           // Get related flags
POST   /api/flags/:id/relations           // Add relation
DELETE /api/flags/:id/relations/:relId    // Remove relation

// Dashboard/stats
GET    /api/flags/stats/summary           // Summary statistics
GET    /api/flags/stats/by-priority       // Breakdown by priority
GET    /api/flags/stats/by-type           // Breakdown by type
GET    /api/flags/stats/by-status         // Breakdown by status
GET    /api/flags/stats/trends            // Time-series trends
```

---

## Summary

This tagging and flagging system provides:

**Tagging:**
- Category-based organization
- Auto-apply rules with expression language
- Usage tracking and analytics
- Bulk operations
- System tags (built-in) + custom tags

**Flagging:**
- Priority-based triage (P0-P3)
- Type classification
- Status workflow
- Assignment and tracking
- Comments and attachments
- Full audit history
- Related flags

**Integration:**
- Tags auto-apply based on conditions
- Flags link to conversations
- Full API for automation
- Database schema for persistence

This is a **developer-first** system optimized for debugging workflows, not end-user simplicity.
