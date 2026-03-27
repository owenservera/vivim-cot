# AITK Web UI Upgrade Design Plan

## Executive Summary

**Current State:** Basic monitoring dashboard with capture controls, conversation list, and provider info.

**Goal:** Transform into a comprehensive data sovereignty control center with advanced visibility, analytics, and configuration capabilities.

---

## 1. Current UI Analysis

### Existing Features [OK]
- Capture start/stop controls
- Certificate installation management
- Real-time status monitoring
- Basic statistics (conversations, providers, models, domains)
- Recent conversations list with search
- Provider grid
- Conversation detail modal
- Auto-refresh (5s polling)

### Current Limitations [Error]
- **Limited Data Visibility:**
  - Only shows last 20 conversations
  - No pagination
  - No filtering by provider/model/date
  - No sorting options
  - No export functionality in UI
  
- **Missing Analytics:**
  - No time-series charts
  - No usage trends
  - No token usage statistics
  - No cost estimation
  - No provider comparison

- **No Configuration Options:**
  - Can't modify settings from UI
  - No theme customization
  - No filter preferences
  - No display settings

- **Poor Data Exploration:**
  - Basic search only
  - No advanced filters
  - No tagging/flagging UI
  - No conversation organization

---

## 2. Proposed Upgrade Features

### 2.1 Enhanced Data Visibility

#### A. Dashboard Improvements
```
New Dashboard Sections:
 Real-time Activity Feed (live capture stream)
 Time-series Charts (conversations over time)
 Provider Distribution (pie/bar chart)
 Token Usage Statistics
 Recent Activity Heatmap
 Quick Stats Cards (enhanced)
```

**New Stats:**
- Total tokens (prompt + completion)
- Estimated cost (by provider)
- Average response time
- Conversations today/week/month
- Top 5 models by usage
- Peak usage hours

#### B. Advanced Conversation Browser
```
Features:
 Infinite scroll / Pagination (50/100/200 per page)
 Multi-column sorting (date, provider, model, length)
 Advanced filters:
    Date range picker
    Provider multi-select
    Model filter
    Confidence threshold
    Min/max length
    Flagged/Tagged only
 Bulk actions (delete, export, tag)
 Grid/List view toggle
 Saved filter presets
```

#### C. Conversation Detail Enhancement
```
Detail View Tabs:
 Overview (current modal content)
 Request/Response (raw JSON)
 Headers (request/response headers)
 Signals (classification signals breakdown)
 Timeline (for streaming conversations)
 Annotations (tags, notes, flagging)

New Actions:
 Copy prompt/response
 Export single conversation
 Add/edit tags
 Add/edit notes
 Flag/unflag
 Share (export link)
 Delete conversation
```

### 2.2 Analytics & Insights

#### A. Usage Analytics Page
```
Charts & Visualizations:
 Conversations over time (line chart)
    Hourly/Daily/Weekly/Monthly
    Compare with previous period
 Provider distribution (pie/donut chart)
 Model usage (bar chart)
 Token usage trends (stacked area)
 Cost estimation (by provider/model)
 Response length distribution (histogram)
 Confidence score distribution
 Domain discovery timeline
```

#### B. Insights Panel
```
Auto-generated Insights:
 "You used 40% more AI today vs yesterday"
 "Most productive hour: 2-3 PM"
 "Top provider this week: OpenAI (60%)"
 "Average 15 conversations/day"
 "Estimated cost: $X.XX this month"
 "New domain detected: example.com"
```

#### C. Export & Reporting
```
Export Options:
 Export formats: JSON, JSONL, CSV, Markdown
 Date range selection
 Provider filter
 Include/exclude raw data
 Scheduled exports (daily/weekly)
 Export templates
```

### 2.3 User Configuration Options

#### A. Settings Page
```
Categories:
 Capture Settings
    Proxy port/host
    Capture mode (proxy/windivert)
    Confidence threshold slider
    Auto-start capture
    Skip domains configuration
 Detection Settings
    Custom domains
    URL patterns
    Enable/disable providers
    Custom signals
 Storage Settings
    Database location
    Retention policy
    Auto-cleanup schedule
    Backup configuration
 Display Settings
    Theme (dark/light/auto)
    Compact/comfortable density
    Items per page
    Chart colors
    Timezone
 Notification Settings
    Desktop notifications
    New domain detected
    Daily summary
    Capture errors
 Advanced Settings
     Debug mode
     Log level
     API keys (for cost calc)
     Reset to defaults
```

#### B. User Preferences (persisted)
```
Preferences:
 Default dashboard view
 Favorite providers
 Saved filters
 Custom tags
 Column visibility
 Sort preferences
 Chart time range default
```

### 2.4 New Pages/Sections

```
Navigation Structure:
 BarChart Dashboard (home)
 [Chat] Conversations (browser)
 ChartUp Analytics (charts & insights)
 [Providers] Providers (management)
 [Tag] Tags (organization)
 Gear Settings (configuration)
 [Info] About (help & docs)
```

---

## 3. Technical Implementation

### 3.1 Frontend Architecture

**Current:** Single HTML file with embedded CSS/JS

**Proposed Upgrade Path:**

#### Option A: Enhanced Single File (Quick Win)
- Keep single-file architecture
- Add Alpine.js for reactivity (CDN, no build)
- Add Chart.js for visualizations (CDN)
- Use Tailwind CSS via CDN
- **Pros:** No build process, easy deployment
- **Cons:** Limited scalability, larger file

#### Option B: Modern Framework (Recommended)
- React + Vite
- Component library: shadcn/ui or Mantine
- State: Zustand or React Query
- Charts: Recharts or Chart.js
- **Pros:** Maintainable, scalable, better DX
- **Cons:** Build step required

**Recommendation:** Start with Option A for immediate value, plan migration to Option B.

### 3.2 New API Endpoints Needed

```python
# Analytics
GET /api/analytics/timeseries?range=7d&interval=hourly
GET /api/analytics/provider-distribution
GET /api/analytics/token-usage
GET /api/analytics/cost-estimate
GET /api/analytics/insights

# Conversations (enhanced)
GET /api/conversations?page=1&limit=50&sort=timestamp&order=desc
GET /api/conversations?provider=openai&model=gpt-4&from=2024-01-01
POST /api/conversations/bulk-delete
POST /api/conversations/bulk-export
PUT /api/conversations/{id}/tags
PUT /api/conversations/{id}/notes
PUT /api/conversations/{id}/flag

# Export
POST /api/export
  - format: json|jsonl|csv|markdown
  - filters: {date_range, providers, models}
  - include_raw: bool

# Settings
GET /api/settings
PUT /api/settings
GET /api/settings/schema  # JSON schema for validation

# Tags
GET /api/tags
POST /api/tags
DELETE /api/tags/{name}

# Activity (real-time)
WS /api/ws/activity  # WebSocket for live feed
```

### 3.3 Database Schema Additions

```sql
-- User preferences
CREATE TABLE user_preferences (
    key TEXT PRIMARY KEY,
    value TEXT,  -- JSON
    updated_at TEXT
);

-- Tags
CREATE TABLE tags (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE,
    color TEXT,
    created_at TEXT
);

-- Conversation tags (many-to-many)
CREATE TABLE conversation_tags (
    conversation_id TEXT,
    tag_id INTEGER,
    PRIMARY KEY (conversation_id, tag_id)
);

-- Export history
CREATE TABLE export_history (
    id INTEGER PRIMARY KEY,
    format TEXT,
    filters TEXT,  -- JSON
    file_path TEXT,
    created_at TEXT
);

-- Usage statistics cache (for performance)
CREATE TABLE stats_cache (
    key TEXT PRIMARY KEY,
    value TEXT,  -- JSON
    computed_at TEXT
);
```

---

## 4. Implementation Phases

### Phase 1: Quick Wins (1-2 days)
- [ ] Enhanced stats cards (tokens, cost, trends)
- [ ] Pagination for conversations
- [ ] Basic filters (provider, date range)
- [ ] Export button (JSON/JSONL)
- [ ] Copy to clipboard buttons
- [ ] Better conversation detail modal

### Phase 2: Analytics (2-3 days)
- [ ] Time-series chart
- [ ] Provider distribution chart
- [ ] Token usage visualization
- [ ] Cost estimation
- [ ] Insights panel

### Phase 3: Configuration (2-3 days)
- [ ] Settings page
- [ ] Theme switcher
- [ ] Display preferences
- [ ] Capture settings UI
- [ ] User preferences persistence

### Phase 4: Advanced Features (3-4 days)
- [ ] Advanced filtering system
- [ ] Tagging system
- [ ] Bulk actions
- [ ] Real-time activity feed (WebSocket)
- [ ] Saved filter presets
- [ ] Scheduled exports

### Phase 5: Polish (1-2 days)
- [ ] Responsive design improvements
- [ ] Loading states & skeletons
- [ ] Error handling
- [ ] Keyboard shortcuts
- [ ] Performance optimization

---

## 5. Design Mockups

### 5.1 Enhanced Dashboard Layout

```

  Header: Logo | Navigation | Search | User Menu                

  Status Bar: [Green] Capturing | BarChart 1,234 convs | Locked Cert OK        

                                                                  
  Quick Stats (6 cards in 2 rows)                               
              
  Convs  Tokens  Cost  Providers Models Today        
   1.2K   456K   $12      12      24     45         
   ↑12%   ↑8%    ↓3%     ↑2       ↑3    ↑5%         
              
                                                                  
  Main Charts (2 columns)                                       
         
    Conversations Over Time     Provider Distribution      
    [Line Chart]                [Donut Chart]              
                                                           
         
                                                                  
  Recent Activity (table with filters)                          
    
   Filters: [Provider ] [Model ] [Date Range ] [[Search]]      
    
   Time       Provider   Model     Prompt     Tokens  Cost   
   2:34 PM    OpenAI     GPT-4     "Explain..   1.2K  $0.03  
   2:31 PM    Anthropic  Claude    "Write..     890   $0.02  
   ...                                                        
   [Load More]                                                
    
                                                                  

```

### 5.2 Settings Page Layout

```

  Settings                                                       

                                                                  
  Sidebar              Main Content                             
      
   Gear General          Capture Settings                     
   [UI] Display                                               
   [Search] Detection        Proxy Port      [8080    ]           
   [Save] Storage          Proxy Host      [127.0.0.1]          
   [Bell] Notifications    Capture Mode    [Proxy   ]          
    AI Backend       Confidence      [====o----] 0.6      
   LockedKey Advanced         Auto-start      [] Enable           
                                            
                         [Save Changes] [Reset]               
                        
                                                                  

```

---

## 6. Component Library

### Reusable Components to Create

```
components/
 StatCard.vue          # Statistic card with trend
 LineChart.vue         # Time-series chart
 DonutChart.vue        # Distribution chart
 ConversationTable.vue # Paginated table
 FilterBar.vue         # Filter controls
 ProviderBadge.vue     # Provider badge
 ModelSelect.vue       # Model dropdown
 DateRangePicker.vue   # Date range input
 SettingsSection.vue   # Settings group
 Toggle.vue            # On/off toggle
 Slider.vue            # Range slider
 Modal.vue             # Modal dialog
 Toast.vue             # Notification
 Skeleton.vue          # Loading state
```

---

## 7. Success Metrics

### Quantitative
- Page load time < 2s
- API response time < 200ms (95th percentile)
- Support 10,000+ conversations without performance degradation
- Export 1,000 conversations in < 10s

### Qualitative
- Users can find any conversation in < 30s
- Settings are discoverable and easy to change
- Charts provide actionable insights
- UI feels responsive and polished

---

## 8. Risks & Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Large dataset performance | High | Pagination, lazy loading, caching |
| Build complexity | Medium | Start with CDN approach, migrate later |
| Feature creep | Medium | Strict phase prioritization |
| Breaking changes | Low | Backward-compatible API design |

---

## 9. Next Steps

1. **Review & Prioritize:** Confirm which features are most important
2. **Phase 1 Implementation:** Start with quick wins
3. **User Testing:** Get feedback on early improvements
4. **Iterate:** Refine based on usage patterns

---

## 10. Appendix: Example User Stories

### As a power user, I want to:
- Filter conversations by date range and provider to find specific chats
- Export all my GPT-4 conversations from last week to analyze them
- See how much I'm spending on AI APIs each month
- Tag important conversations for later reference

### As a new user, I want to:
- Understand what data is being captured at a glance
- Easily configure settings without editing YAML files
- See which AI providers are supported
- Get help when something goes wrong

### As an admin, I want to:
- Monitor capture status across multiple machines
- Configure retention policies to manage disk space
- Schedule regular backups
- Debug issues with detailed logs

---

**Document Version:** 1.0  
**Created:** 2026-03-27  
**Status:** Ready for Review
