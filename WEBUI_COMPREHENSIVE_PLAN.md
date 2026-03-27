# AITK WebUI Comprehensive Upgrade Plan

## Executive Summary

**Current State:** Basic single-page HTML dashboard with minimal state management, limited visibility into system operations, and no configuration capabilities.

**Target State:** A comprehensive, fully-responsive development control center with real-time system visibility, advanced analytics, complete configuration management, and future-proof architecture.

---

## 1. Vision: What Developers Need During Development

### 1.1 Core Questions the WebUI Must Answer

| Category | Questions |
|----------|-----------|
| **System Health** | Is capture running? Is proxy listening? Are certificates valid? Is database accessible? What's the memory/CPU usage? |
| **Traffic Flow** | How many requests captured? What's the throughput? Any errors? What domains are being hit? |
| **Detection Quality** | What's the confidence distribution? Which signals are firing? Any false positives/negatives? |
| **Data Storage** | How many conversations stored? Database size? Growth rate? Export status? |
| **Configuration** | What settings are active? Can I change them live? What's the config file path? |
| **Diagnostics** | What errors occurred? Any warnings? Log viewer? Debug information? |

### 1.2 Developer Personas

| Persona | Needs |
|---------|-------|
| **First-time User** | Clear setup wizard, certificate installation, quick start guide, troubleshooting |
| **Daily Developer** | Quick status overview, start/stop controls, recent captures, search |
| **Power User** | Advanced filtering, analytics, export, configuration, bulk operations |
| **System Admin** | Resource monitoring, log access, performance metrics, backup/restore |
| **Debugging Session** | Real-time traffic view, request/response inspection, signal breakdown, replay |

---

## 2. Comprehensive Feature Specification

### 2.1 Dashboard (Home Page)

#### 2.1.1 System Status Bar (Always Visible)
```
┌─────────────────────────────────────────────────────────────────────────────┐
│ [AITK] Control Panel    │ 🟢 Capturing │ 🟢 Cert OK │ 🟢 DB: 45MB │ v2.1.0 │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Status Indicators:**
- Capture State: Running/Stopped/Starting/Stopping/Error
- Certificate Status: OK/Needed/Expiring/Mismatch
- Database Status: OK/Full/Corrupted/Disconnected
- Proxy Status: Listening/Blocked/Not Running
- System Resources: CPU %, Memory MB, Disk MB

#### 2.1.2 Quick Stats Cards (6 Cards)
```
┌──────────────┬──────────────┬──────────────┬──────────────┬──────────────┬──────────────┐
│ Conversations│ Tokens       │ Est. Cost    │ Providers    │ Models       │ Domains      │
│    1,234     │   456.7K     │    $12.45    │     12       │     24       │     89       │
│   ↑12% today │  ↑8% today   │  ↓3% vs est  │   ↑2 new     │   ↑3 new     │   ↑5 new     │
└──────────────┴──────────────┴──────────────┴──────────────┴──────────────┴──────────────┘
```

#### 2.1.3 Real-Time Activity Feed
```
┌─────────────────────────────────────────────────────────────────────────────┐
│ Live Traffic Feed (WebSocket)                                  [Pause] [Clear]│
├─────────────────────────────────────────────────────────────────────────────┤
│ 14:32:45  [OpenAI]  api.openai.com    ✓ Captured    1.2KB    95% confidence│
│ 14:32:43  [Anthropic] claude.ai       ✓ Captured    890B     92% confidence│
│ 14:32:40  [Unknown]   example.com     ⚠ Low conf    456B     45% confidence│
│ 14:32:38  [Google]    gemini.google   ✓ Captured    2.1KB    98% confidence│
└─────────────────────────────────────────────────────────────────────────────┘
```

#### 2.1.4 Time-Series Chart
```
┌─────────────────────────────────────────────────────────────────────────────┐
│ Conversations Over Time                                    [1h|6h|24h|7d|30d]│
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│    ╭─╮         ╭──╮                      ╭──╮                              │
│   ╭╯ ╰╮       ╭╯  ╰╮                    ╭╯  ╰╮                             │
│  ╭╯   ╰╮     ╭╯    ╰──╮              ╭──╯    ╰╮                            │
│ ╭╯     ╰╮   ╭╯         ╰╮            ╭╯        ╰╮                           │
│─╯         ╰─╯           ╰────────────╯          ╰──────                      │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### 2.1.5 Provider Distribution Chart
```
┌─────────────────────────────────────────────────────────────────────────────┐
│ Provider Distribution                                          [Pie|Bar]    │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│        OpenAI ████████████████████████░░░░░░░░░░░░  45% (567)               │
│      Anthropic ████████████████░░░░░░░░░░░░░░░░░░  28% (345)               │
│        Google  ████████░░░░░░░░░░░░░░░░░░░░░░░░░░  15% (189)               │
│     DeepSeek   ████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░   8% (98)                │
│         Other  ██░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░   4% (35)                │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

### 2.2 Conversations Page

#### 2.2.1 Advanced Conversation Browser
```
┌─────────────────────────────────────────────────────────────────────────────┐
│ [Chat] Conversations                                    [Export] [Delete]   │
├─────────────────────────────────────────────────────────────────────────────┤
│ Filters:                                                                    │
│ [Provider ▼] [Model ▼] [Date Range ▼] [Confidence ▼] [Flagged ▼] [Search 🔍]│
│                                                                             │
│ Saved Filters: [All] [Today] [This Week] [OpenAI Only] [High Confidence] [+]│
├─────────────────────────────────────────────────────────────────────────────┤
│ ☐ │ Time      │ Provider  │ Model    │ Preview           │ Tokens │ Cost  │
├───┼───────────┼───────────┼──────────┼───────────────────┼────────┼───────┤
│ ☐ │ 2:34 PM   │ OpenAI    │ GPT-4    │ "Explain quantum..│  1.2K  │ $0.03 │
│ ☐ │ 2:31 PM   │ Anthropic │ Claude   │ "Write Python.."  │  890   │ $0.02 │
│ ☐ │ 2:28 PM   │ Google    │ Gemini   │ "Help me debug.." │  2.1K  │ $0.05 │
│ ☐ │ 2:25 PM   │ DeepSeek  │ DeepSeek │ "Translate this.."│  567   │ $0.01 │
├───┴───────────┴───────────┴──────────┴───────────────────┴────────┴───────┤
│ Showing 1-50 of 1,234                          [< Prev] [1] [2] [3] [Next >]│
└─────────────────────────────────────────────────────────────────────────────┘
```

**Features:**
- Infinite scroll OR pagination (configurable)
- Multi-select for bulk actions
- Column sorting (click headers)
- Column visibility toggle
- Row density: Compact/Comfortable
- Grid/List view toggle
- Quick preview on hover
- Star/Flag important conversations

#### 2.2.2 Conversation Detail Modal (Enhanced)
```
┌─────────────────────────────────────────────────────────────────────────────┐
│ Conversation Details                                          [Copy] [X]    │
├─────────────────────────────────────────────────────────────────────────────┤
│ Tabs: [Overview] [Request/Response] [Headers] [Signals] [Timeline] [Notes]  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│ Overview Tab:                                                               │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ ID:        abc123def456...              Time:      3/27/2026 2:34 PM   │ │
│ │ Provider:  OpenAI                       Model:     gpt-4               │ │
│ │ Host:      api.openai.com              Confidence: 95%                 │ │
│ │ Tokens:    1,234 (prompt: 456, completion: 778)                         │ │
│ │ Est Cost:  $0.03                                                         │ │
│ │ Duration:  2.3s                                                          │ │
│ │ Tags:      [important] [work] [+]                                         │ │
│ │ Flagged:   [✓]                                                            │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│ Request/Response Tab:                                                       │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ [Request]                                              [Copy] [Format]  │ │
│ │ POST /v1/chat/completions                                                │ │
│ │ {                                                                        │ │
│ │   "model": "gpt-4",                                                     │ │
│ │   "messages": [{"role": "user", "content": "Explain..."}]              │ │
│ │ }                                                                        │ │
│ ├─────────────────────────────────────────────────────────────────────────┤ │
│ │ [Response]                                             [Copy] [Format]  │ │
│ │ 200 OK                                                                   │ │
│ │ {                                                                        │ │
│ │   "choices": [{"message": {"content": "Quantum computing..."}}]        │ │
│ │ }                                                                        │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

### 2.3 Analytics Page

#### 2.3.1 Usage Analytics Dashboard
```
┌─────────────────────────────────────────────────────────────────────────────┐
│ ChartUp Analytics                                                           │
├─────────────────────────────────────────────────────────────────────────────┤
│ Time Range: [Today ▼]  Compare: [✓] Previous Period                         │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│ ┌─────────────────────────────┬───────────────────────────────────────────┐ │
│ │ Conversations Over Time     │ Token Usage Trends                        │ │
│ │ [Line Chart]                │ [Stacked Area Chart]                      │ │
│ │                             │                                           │ │
│ │                             │                                           │ │
│ └─────────────────────────────┴───────────────────────────────────────────┘ │
│                                                                             │
│ ┌─────────────────────────────┬───────────────────────────────────────────┐ │
│ │ Cost Analysis               │ Response Time Distribution                │ │
│ │ [Bar Chart by Provider]     │ [Histogram]                               │ │
│ │                             │                                           │ │
│ │                             │                                           │ │
│ └─────────────────────────────┴───────────────────────────────────────────┘ │
│                                                                             │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ Confidence Score Distribution                                           │ │
│ │ [Histogram with bins: 0-20%, 20-40%, ..., 80-100%]                     │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### 2.3.2 Insights Panel (AI-Generated)
```
┌─────────────────────────────────────────────────────────────────────────────┐
│ [Lightbulb] Insights                                                        │
├─────────────────────────────────────────────────────────────────────────────┤
│ 💡 You used 40% more AI today vs yesterday (156 vs 98 conversations)       │
│ 💡 Most productive hour: 2-3 PM (23 conversations captured)                │
│ 💡 Top provider this week: OpenAI (60% of traffic)                         │
│ 💡 Average 15 conversations/day over last 7 days                           │
│ 💡 Estimated cost this month: $12.45 (projected: $37.35)                   │
│ ⚠️  New domain detected: api.newservice.com (not classified)               │
│ 💡 Your average response length increased 15% this week                    │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

### 2.4 Providers Page

#### 2.4.1 Provider Management
```
┌─────────────────────────────────────────────────────────────────────────────┐
│ [Providers] AI Providers                                [Refresh from LiteLLM]│
├─────────────────────────────────────────────────────────────────────────────┤
│ Search: [🔍]  Filter: [All ▼]  Sort: [Name ▼]  View: [Grid|List]           │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│ ┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐             │
│ │ [OpenAI]         │ │ [Anthropic]      │ │ [Google]         │             │
│ │ 🌐 12 domains    │ │ 🌐 8 domains     │ │ 🌐 6 domains     │             │
│ │ 💬 567 convs     │ │ 💬 345 convs     │ │ 💬 189 convs     │             │
│ │ 📊 45% of traffic│ │ 📊 28% of traffic│ │ 📊 15% of traffic│             │
│ │ [Details] [Edit] │ │ [Details] [Edit] │ │ [Details] [Edit] │             │
│ └──────────────────┘ └──────────────────┘ └──────────────────┘             │
│                                                                             │
│ Total: 45 providers | 234 domains | Last refresh: 2 hours ago              │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### 2.4.2 Provider Detail View
```
┌─────────────────────────────────────────────────────────────────────────────┐
│ OpenAI                                                          [Back]      │
├─────────────────────────────────────────────────────────────────────────────┤
│ Overview:                                                                   │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ Domains: api.openai.com, api.openai.azure.com, openai.com              │ │
│ │ Models: gpt-4, gpt-4-turbo, gpt-3.5-turbo, gpt-3.5-turbo-16k          │ │
│ │ First Seen: 2024-01-15                                                 │ │
│ │ Last Activity: 2 minutes ago                                           │ │
│ │ Total Conversations: 567                                               │ │
│ │ Total Tokens: 234,567                                                  │ │
│ │ Estimated Cost: $5.67                                                  │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│ Configuration:                                                              │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ Enabled: [✓]                                                           │ │
│ │ Confidence Threshold: [══════════════════○────] 0.85                   │ │
│ │ Custom Domains: [+ Add Domain]                                         │ │
│ │   • api.openai.com                                                     │ │
│ │   • api.openai.azure.com                                               │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

### 2.5 Tags Page

#### 2.5.1 Tag Management
```
┌─────────────────────────────────────────────────────────────────────────────┐
│ [Tag] Tags & Organization                                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│ Create Tag: [Name] [Color Picker] [Create]                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ Tag              │ Color  │ Count │ Actions                            │ │
│ ├──────────────────┼────────┼───────┼────────────────────────────────────┤ │
│ │ [●] important    │  Red   │  45   │ [Edit] [Delete]                    │ │
│ │ [●] work         │  Blue  │  123  │ [Edit] [Delete]                    │ │
│ │ [●] personal     │ Green  │  67   │ [Edit] [Delete]                    │ │
│ │ [●] code         │ Yellow │  89   │ [Edit] [Delete]                    │ │
│ │ [●] research     │ Purple │  34   │ [Edit] [Delete]                    │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│ Bulk Tagging: Select conversations above to apply tags in bulk            │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

### 2.6 Settings Page

#### 2.6.1 Settings Categories
```
┌─────────────────────────────────────────────────────────────────────────────┐
│ ⚙️ Settings                                                                 │
├──────────────┬──────────────────────────────────────────────────────────────┤
│              │                                                              │
│ [Gear] General│ Capture Settings                                            │
│ [UI] Display  │ ┌────────────────────────────────────────────────────────┐ │
│ [Search] Detection│ Proxy Host:      [127.0.0.1              ]            │ │
│ [Save] Storage  │ Proxy Port:      [9876                   ]            │ │
│ [Bell] Notifications│ Capture Mode:    [Proxy ▼]                │ │
│ [Info] About    │ Auto-start:      [✓] Enable                             │ │
│ [Lock] Advanced │ Confidence Threshold:                                  │ │
│              │ [════════════════════════○──────] 0.60                    │ │
│              │                                                              │ │
│              │ [Save Changes] [Reset to Defaults]                          │ │
│              │                                                              │ │
│              └──────────────────────────────────────────────────────────────┘ │
│              │                                                              │
│              │ Detection Settings                                            │
│              │ ┌────────────────────────────────────────────────────────┐ │
│              │ │ Custom Domains:                                        │ │
│              │ │ [+ Add Domain]                                         │ │
│              │ │                                                        │ │
│              │ │ Custom URL Patterns:                                   │ │
│              │ │ [+ Add Pattern]                                        │ │
│              │ └────────────────────────────────────────────────────────┘ │
│              │                                                              │
└──────────────┴──────────────────────────────────────────────────────────────┘
```

#### 2.6.2 Settings Sections

**General Settings:**
- Proxy host/port
- Capture mode (Proxy/WinDivert/Both)
- Auto-start on launch
- System tray integration

**Detection Settings:**
- Confidence threshold slider
- Custom domain management
- Custom URL patterns
- Enable/disable providers
- Custom signal definitions

**Storage Settings:**
- Database location
- Retention policy (days)
- Max database size
- Auto-cleanup schedule
- Backup configuration
- Export defaults

**Display Settings:**
- Theme (Dark/Light/Auto/System)
- Density (Compact/Comfortable)
- Items per page (20/50/100/200)
- Chart time range default
- Date/time format
- Timezone

**Notification Settings:**
- Desktop notifications
- New domain detected
- Daily summary email
- Capture errors
- Low disk space warning

**Advanced Settings:**
- Debug mode toggle
- Log level (DEBUG/INFO/WARNING/ERROR)
- API keys management (for cost calculation)
- Webhook configuration
- Custom CSS/JS injection
- Reset to defaults

---

### 2.7 Diagnostics Page

#### 2.7.1 System Diagnostics
```
┌─────────────────────────────────────────────────────────────────────────────┐
│ [Stethoscope] Diagnostics                                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│ System Health:                                                              │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ Component          │ Status  │ Details                                 │ │
│ ├────────────────────┼─────────┼─────────────────────────────────────────┤ │
│ │ Capture Service    │ 🟢 OK   │ Running (PID: 12345)                    │ │
│ │ Proxy Server       │ 🟢 OK   │ Listening on 127.0.0.1:9876            │ │
│ │ Certificate        │ 🟢 OK   │ Valid, expires 2027-03-27              │ │
│ │ Database           │ 🟢 OK   │ 45.6 MB, 1,234 conversations           │ │
│ │ System Proxy       │ 🟢 OK   │ Configured                              │ │
│ │ Memory Usage       │ 🟡 78%  │ 1.2 GB / 1.5 GB                        │ │
│ │ Disk Space         │ 🟢 OK   │ 234 GB free                            │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│ Recent Errors:                                                              │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ Time      │ Level   │ Component │ Message                              │ │
│ ├───────────┼─────────┼───────────┼──────────────────────────────────────┤ │
│ │ 14:30:45  │ WARNING │ Classifier│ Low confidence (0.45) for example.com│ │
│ │ 14:28:12  │ ERROR   │ Proxy     │ Connection reset by peer             │ │
│ │ 14:25:33  │ INFO    │ Vault     │ Database backup completed            │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│ [View Full Logs] [Export Diagnostics] [Run Health Check]                   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

#### 2.7.2 Log Viewer
```
┌─────────────────────────────────────────────────────────────────────────────┐
│ [File] Log Viewer                                                           │
├─────────────────────────────────────────────────────────────────────────────┤
│ Filters: [All Levels ▼] [All Components ▼] [Search logs 🔍] [Auto-scroll ✓]│
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│ 14:32:45.123 [INFO] [Proxy] Request captured: POST api.openai.com/v1/chat  │
│ 14:32:45.125 [DEBUG] [Classifier] Analyzing response... 15 signals checked  │
│ 14:32:45.127 [INFO] [Classifier] Detected: OpenAI (confidence: 0.95)       │
│ 14:32:45.130 [INFO] [Vault] Storing conversation: abc123def456             │
│ 14:32:44.890 [WARNING] [Proxy] Slow response from gemini.google.com (3.2s) │
│ 14:32:43.456 [ERROR] [Proxy] Connection timeout: api.example.com           │
│                                                                             │
│                                                                             │
│ [Clear] [Export] [Download]                                                 │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

### 2.8 Export Page

#### 2.8.1 Export Center
```
┌─────────────────────────────────────────────────────────────────────────────┐
│ [Download] Export Center                                                    │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│ Export Configuration:                                                       │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ Format:        [JSON ▼]  (JSON, JSONL, CSV, Markdown, HTML)             │ │
│ │ Date Range:    [2024-01-01] to [2024-03-27]                            │ │
│ │ Providers:     [All ▼]  (Select specific providers)                     │ │
│ │ Include:       [✓] Raw data  [✓] Headers  [ ] Metadata                  │ │
│ │ Compression:   [None ▼]  (None, ZIP, GZ)                                │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
│ Preview: ~1,234 conversations | ~45.6 MB                                    │
│                                                                             │
│ [Start Export] [Schedule Export] [View Export History]                     │
│                                                                             │
│ Export History:                                                             │
│ ┌─────────────────────────────────────────────────────────────────────────┐ │
│ │ Date       │ Format │ Size   │ Conversations │ Status    │ Actions     │ │
│ ├────────────┼────────┼────────┼───────────────┼───────────┼─────────────┤ │
│ │ 2024-03-26 │ JSONL  │ 12.3MB │ 567           │ ✓ Complete│ [Download]  │ │
│ │ 2024-03-25 │ JSON   │ 23.4MB │ 890           │ ✓ Complete│ [Download]  │ │
│ │ 2024-03-24 │ CSV    │ 8.9MB  │ 345           │ ✓ Complete│ [Download]  │ │
│ └─────────────────────────────────────────────────────────────────────────┘ │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

### 2.9 Real-Time Features

#### 2.9.1 WebSocket Events
```javascript
// Events to subscribe to:
{
  "event": "traffic.captured",
  "data": {
    "timestamp": "2024-03-27T14:32:45Z",
    "provider": "OpenAI",
    "model": "gpt-4",
    "host": "api.openai.com",
    "confidence": 0.95,
    "tokens": 1234,
    "duration_ms": 2345
  }
}

{
  "event": "system.status",
  "data": {
    "capture_running": true,
    "proxy_listening": true,
    "cpu_percent": 12.5,
    "memory_mb": 256,
    "disk_mb": 45678,
    "conversations_today": 156
  }
}

{
  "event": "errorOccurred",
  "data": {
    "level": "ERROR",
    "component": "Proxy",
    "message": "Connection timeout",
    "timestamp": "2024-03-27T14:32:45Z"
  }
}
```

---

## 3. System-Level State Visibility

### 3.1 State Categories

| Category | State Variables | Update Frequency |
|----------|----------------|------------------|
| **Capture** | is_running, pid, start_time, mode, port | On change + 1s poll |
| **Proxy** | is_listening, connections_active, requests_total, errors_total | 1s poll |
| **Certificate** | is_installed, expires_at, hash_match, store_locations | On change |
| **Database** | size_mb, conversation_count, last_write, health_status | 5s poll |
| **System** | cpu_percent, memory_mb, disk_mb, network_bytes | 2s poll |
| **Traffic** | requests_per_second, avg_response_time, error_rate | 1s poll |
| **Detection** | confidence_avg, signals_fired, unknown_domains | Per request |

### 3.2 State Management Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              Frontend (React/Vue)                           │
├─────────────────────────────────────────────────────────────────────────────┤
│  State Manager (Zustand/Redux)                                              │
│  ├─ systemState: { capture, proxy, cert, db, system }                      │
│  ├─ trafficState: { liveFeed, stats, errors }                              │
│  └─ uiState: { theme, filters, preferences }                               │
├─────────────────────────────────────────────────────────────────────────────┤
│  WebSocket Client (real-time)        │  REST Client (on-demand)            │
│  ├─ traffic.captured                 │  ├─ GET /api/conversations          │
│  ├─ system.status                    │  ├─ GET /api/analytics              │
│  └─ error.occurred                   │  └─ GET /api/settings               │
└─────────────────────────────────────────────────────────────────────────────┘
         │                                       │
         └───────────────────┬───────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────────────────┐
│                           Backend (FastAPI)                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│  State Aggregator                                                           │
│  ├─ SystemMonitor (CPU, memory, disk)                                      │
│  ├─ ProxyMonitor (mitmdump process, connections)                           │
│  ├─ DatabaseMonitor (size, count, health)                                  │
│  └─ CertificateMonitor (expiry, hash, installation)                        │
├─────────────────────────────────────────────────────────────────────────────┤
│  WebSocket Server                     │  REST API                           │
│  ├─ Broadcast state updates          │  ├─ CRUD operations                 │
│  └─ Handle subscriptions             │  └─ Complex queries                 │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Technical Architecture

### 4.1 Frontend Stack Options

#### Option A: Enhanced Single File (Quick Win - 1 day)
```html
<!-- Keep single-file architecture -->
<script src="https://cdn.jsdelivr.net/npm/alpinejs@3.x.x/dist/cdn.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.x.x/dist/chart.umd.js"></script>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/tailwindcss@3.x.x/dist/tailwind.min.css">
```

**Pros:**
- No build process
- Easy deployment
- Backward compatible

**Cons:**
- Limited scalability
- Larger file size
- Harder to maintain

#### Option B: Modern Framework (Recommended - 3-5 days)
```json
{
  "framework": "React 18 + Vite",
  "ui": "shadcn/ui + Tailwind CSS",
  "state": "Zustand",
  "charts": "Recharts",
  "websocket": "native WebSocket API"
}
```

**Pros:**
- Component-based
- Better developer experience
- Easier to test
- Future-proof

**Cons:**
- Build step required
- Larger initial setup

### 4.2 New API Endpoints

```python
# System State
GET /api/state/system           # Full system state
GET /api/state/capture          # Capture state only
GET /api/state/proxy            # Proxy state only
GET /api/state/database         # Database state only
GET /api/state/certificate      # Certificate state only

# Analytics
GET /api/analytics/timeseries?range=7d&interval=hourly
GET /api/analytics/provider-distribution
GET /api/analytics/token-usage
GET /api/analytics/cost-estimate?provider_api_keys={}
GET /api/analytics/insights     # AI-generated insights
GET /api/analytics/confidence-distribution

# Conversations (Enhanced)
GET /api/conversations?page=1&limit=50&sort=timestamp&order=desc
GET /api/conversations?provider=openai&model=gpt-4&from=2024-01-01&to=2024-03-27
GET /api/conversations?confidence_min=0.8&flagged=true
POST /api/conversations/bulk-delete
POST /api/conversations/bulk-export
PUT /api/conversations/{id}/tags
PUT /api/conversations/{id}/notes
PUT /api/conversations/{id}/flag
DELETE /api/conversations/{id}

# Export
POST /api/export
  Body: {format, date_range, providers, include_raw, compression}
GET /api/export/history
GET /api/export/{id}/download
DELETE /api/export/{id}

# Settings
GET /api/settings
PUT /api/settings
GET /api/settings/schema  # JSON schema for validation
POST /api/settings/reset

# Tags
GET /api/tags
POST /api/tags
PUT /api/tags/{id}
DELETE /api/tags/{id}

# Logs
GET /api/logs?level=INFO&limit=100&component=Proxy
GET /api/logs/stream  # SSE stream
POST /api/logs/clear

# Diagnostics
GET /api/diagnostics/health
GET /api/diagnostics/report
POST /api/diagnostics/run-check

# WebSocket
WS /api/ws/state  # Real-time state updates
```

### 4.3 Database Schema Additions

```sql
-- User preferences
CREATE TABLE IF NOT EXISTS user_preferences (
    key TEXT PRIMARY KEY,
    value TEXT,  -- JSON
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Tags
CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    color TEXT DEFAULT '#60a5fa',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- Conversation tags (many-to-many)
CREATE TABLE IF NOT EXISTS conversation_tags (
    conversation_id TEXT NOT NULL,
    tag_id INTEGER NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (conversation_id, tag_id),
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
);

-- Export history
CREATE TABLE IF NOT EXISTS export_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    format TEXT NOT NULL,
    filters TEXT,  -- JSON
    file_path TEXT,
    file_size INTEGER,
    conversation_count INTEGER,
    status TEXT DEFAULT 'pending',  -- pending, processing, complete, failed
    error_message TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    completed_at TEXT
);

-- Usage statistics cache (for performance)
CREATE TABLE IF NOT EXISTS stats_cache (
    key TEXT PRIMARY KEY,
    value TEXT,  -- JSON
    computed_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- User notes on conversations
CREATE TABLE IF NOT EXISTS conversation_notes (
    conversation_id TEXT PRIMARY KEY,
    notes TEXT,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);

-- Session state (for real-time tracking)
CREATE TABLE IF NOT EXISTS session_state (
    key TEXT PRIMARY KEY,
    value TEXT,  -- JSON
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);
```

---

## 5. Responsive Design Strategy

### 5.1 Breakpoints

```css
/* Mobile First Approach */
sm: 640px   /* Small tablets */
md: 768px   /* Tablets */
lg: 1024px  /* Laptops */
xl: 1280px  /* Desktops */
2xl: 1536px /* Large screens */
```

### 5.2 Responsive Layouts

**Dashboard - Mobile (< 640px):**
```
┌─────────────────┐
│ Header          │
├─────────────────┤
│ Status Bar      │
├─────────────────┤
│ Stats (1 col)   │
│ Stats (1 col)   │
│ Stats (1 col)   │
├─────────────────┤
│ Chart (1 col)   │
├─────────────────┤
│ Feed (1 col)    │
└─────────────────┘
```

**Dashboard - Tablet (768px - 1024px):**
```
┌─────────────────────────────────┐
│ Header                          │
├─────────────────────────────────┤
│ Status Bar                      │
├─────────────────────────────────┤
│ Stats (3 cols)                  │
├─────────────────────────────────┤
│ Chart (1 col, full width)       │
├─────────────────────────────────┤
│ Feed (1 col)                    │
└─────────────────────────────────┘
```

**Dashboard - Desktop (> 1024px):**
```
┌─────────────────────────────────────────────────────┐
│ Header                                              │
├─────────────────────────────────────────────────────┤
│ Status Bar                                          │
├─────────────────────────────────────────────────────┤
│ Stats (6 cols)                                      │
├─────────────────────────────────────────────────────┤
│ Chart (2 cols)        │ Feed (1 col)                │
│                       │                             │
└─────────────────────────────────────────────────────┘
```

### 5.3 Touch-Friendly UI

- Minimum touch target: 44x44px
- Swipe gestures for mobile navigation
- Pull-to-refresh on mobile
- Long-press for context menus
- Bottom navigation bar on mobile

---

## 6. Implementation Phases

### Phase 1: Foundation (2-3 days)
- [ ] Set up React + Vite project structure
- [ ] Configure Tailwind CSS + shadcn/ui
- [ ] Create component library (Button, Card, Table, Modal, etc.)
- [ ] Implement state management (Zustand)
- [ ] Set up WebSocket connection
- [ ] Create layout system (Header, Sidebar, Main)
- [ ] Implement theme system (Dark/Light)

### Phase 2: Core Features (3-4 days)
- [ ] Dashboard with real-time stats
- [ ] Enhanced conversation browser with pagination
- [ ] Advanced filtering system
- [ ] Conversation detail modal with tabs
- [ ] Tagging system UI
- [ ] Settings page (basic)
- [ ] Export functionality

### Phase 3: Analytics (2-3 days)
- [ ] Time-series charts (Recharts)
- [ ] Provider distribution charts
- [ ] Token usage visualization
- [ ] Cost estimation (with API key config)
- [ ] Insights panel
- [ ] Confidence distribution chart

### Phase 4: Advanced Features (3-4 days)
- [ ] Real-time activity feed (WebSocket)
- [ ] Bulk operations
- [ ] Saved filter presets
- [ ] Scheduled exports
- [ ] Log viewer with filtering
- [ ] Diagnostics page
- [ ] Provider management

### Phase 5: Polish & Optimization (2-3 days)
- [ ] Responsive design for all breakpoints
- [ ] Loading states & skeletons
- [ ] Error handling & retry logic
- [ ] Keyboard shortcuts
- [ ] Performance optimization (memoization, virtualization)
- [ ] Accessibility (ARIA labels, keyboard navigation)
- [ ] PWA support (offline mode, install prompt)

### Phase 6: Testing & Documentation (1-2 days)
- [ ] Unit tests for components
- [ ] Integration tests for API calls
- [ ] E2E tests for critical flows
- [ ] User documentation
- [ ] Developer documentation
- [ ] Deployment guide

---

## 7. Success Metrics

### Quantitative
| Metric | Target | Measurement |
|--------|--------|-------------|
| Page Load Time | < 2s | Lighthouse |
| API Response Time | < 200ms (p95) | Backend monitoring |
| WebSocket Latency | < 100ms | Frontend timing |
| Support Conversations | 10,000+ | Performance tests |
| Export Speed | 1,000 convs in < 10s | Benchmark |
| Bundle Size | < 500KB gzipped | Webpack bundle analyzer |

### Qualitative
- [ ] Users can find any conversation in < 30s
- [ ] Settings are discoverable and easy to change
- [ ] Charts provide actionable insights
- [ ] UI feels responsive and polished
- [ ] Mobile experience is fully functional
- [ ] Error messages are clear and helpful

---

## 8. Risk Mitigation

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| Large dataset performance | High | Medium | Pagination, virtualization, server-side filtering |
| WebSocket connection drops | Medium | High | Auto-reconnect, fallback to polling |
| Build complexity | Medium | High | Start simple, add complexity gradually |
| Feature creep | High | High | Strict prioritization, MVP first |
| Browser compatibility | Low | Low | Modern browsers only, graceful degradation |
| Memory leaks | Medium | Medium | Proper cleanup, React DevTools monitoring |

---

## 9. Future Enhancements (Backlog)

### AI-Powered Features
- [ ] Auto-tagging using LLM
- [ ] Conversation summarization
- [ ] Smart search with semantic understanding
- [ ] Anomaly detection in traffic patterns
- [ ] Predictive cost forecasting

### Collaboration Features
- [ ] Share conversations (export links)
- [ ] Team workspaces
- [ ] Comments and annotations
- [ ] Version history

### Advanced Analytics
- [ ] Custom dashboards
- [ ] Alert rules (e.g., "Notify when cost > $10/day")
- [ ] Trend analysis
- [ ] Comparative analysis (week-over-week)

### Integrations
- [ ] Export to Notion
- [ ] Sync to Google Drive
- [ ] Webhook notifications
- [ ] API for external tools

### Developer Tools
- [ ] Request replay
- [ ] Mock server mode
- [ ] Traffic manipulation
- [ ] Custom signal definitions

---

## 10. Appendix: Component Inventory

### Core Components
```
components/
├── ui/
│   ├── Button.tsx
│   ├── Card.tsx
│   ├── Table.tsx
│   ├── Modal.tsx
│   ├── Input.tsx
│   ├── Select.tsx
│   ├── Badge.tsx
│   ├── Toast.tsx
│   ├── Skeleton.tsx
│   └── ...
├── charts/
│   ├── LineChart.tsx
│   ├── BarChart.tsx
│   ├── PieChart.tsx
│   ├── AreaChart.tsx
│   └── ...
├── layout/
│   ├── Header.tsx
│   ├── Sidebar.tsx
│   ├── Footer.tsx
│   └── PageLayout.tsx
├── dashboard/
│   ├── StatCard.tsx
│   ├── ActivityFeed.tsx
│   ├── ProviderDistribution.tsx
│   └── TimeSeriesChart.tsx
├── conversations/
│   ├── ConversationTable.tsx
│   ├── ConversationDetail.tsx
│   ├── FilterBar.tsx
│   └── BulkActions.tsx
├── settings/
│   ├── SettingsLayout.tsx
│   ├── SettingsSection.tsx
│   ├── Toggle.tsx
│   └── Slider.tsx
└── ...
```

### Hooks
```
hooks/
├── useWebSocket.ts
├── useSystemState.ts
├── useConversations.ts
├── useAnalytics.ts
├── useSettings.ts
├── useExport.ts
└── ...
```

### State Stores
```
stores/
├── systemStore.ts
├── conversationStore.ts
├── settingsStore.ts
├── uiStore.ts
└── ...
```

---

**Document Version:** 1.0
**Created:** 2026-03-27
**Status:** Ready for Review
**Next Steps:** Gap Analysis → Implementation Planning → Phase 1 Kickoff
