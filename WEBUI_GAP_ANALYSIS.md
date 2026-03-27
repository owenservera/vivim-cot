# AITK WebUI Current Wiring Gap Analysis

## Executive Summary

**Current State:** Single-file HTML frontend with embedded JavaScript, minimal state management, basic polling-based updates, limited debugging capabilities.

**Target State:** React + Vite + TypeScript application with comprehensive debugging tools, real-time WebSocket updates, network inspection, and full system visibility.

**Gap Severity:** **CRITICAL** - Current architecture is fundamentally unsuited for a development/debugging tool.

---

## 1. Architecture Gap Analysis

### 1.1 Frontend Architecture

| Aspect | Current State | Target State | Gap | Priority |
|--------|--------------|--------------|-----|----------|
| **Framework** | Vanilla JS in single HTML file | React 18 + TypeScript | Complete rewrite needed | P0 |
| **Build System** | None (static file) | Vite 5+ with HMR | New infrastructure | P0 |
| **State Management** | Global variables | Zustand + Redux DevTools | New architecture | P0 |
| **Type Safety** | None | TypeScript 5.3+ | Complete type system | P0 |
| **Component Model** | None (spaghetti code) | Component-based (shadcn/ui) | Complete rewrite | P0 |
| **Routing** | None (single page) | React Router 6+ | New system | P1 |
| **Styling** | Embedded CSS | Tailwind CSS + CSS Modules | Migration needed | P1 |

**Code Quality Issues:**
```typescript
// CURRENT: Global variables, no type safety
let refreshTimer = null;
let conversations = [];

async function refreshStatus() {
    const res = await fetch('/api/status');
    const data = await res.json();
    // Direct DOM manipulation
    document.getElementById('statConversations').textContent = data.stats.total_conversations || 0;
}

// TARGET: Typed state, component-based
interface SystemState {
  capture: { isRunning: boolean; pid: number | null }
  stats: { total_conversations: number }
}

const useSystemStore = create<SystemState>()(devtools((set) => ({
  capture: { isRunning: false, pid: null },
  stats: { total_conversations: 0 },
  setCaptureRunning: (running) => set({ capture: { ...get().capture, isRunning: running } }),
})))

function StatCard() {
  const stats = useSystemStore((state) => state.stats)
  return <div>{stats.total_conversations}</div>
}
```

### 1.2 Data Flow

| Aspect | Current State | Target State | Gap | Priority |
|--------|--------------|--------------|-----|----------|
| **Data Fetching** | Manual fetch() calls | TanStack Query with caching | New pattern | P0 |
| **Real-time Updates** | 5-second polling | WebSocket + optimistic updates | New infrastructure | P0 |
| **Error Handling** | Basic try/catch | Error boundaries + toast notifications | Incomplete | P1 |
| **Loading States** | None | Skeleton loaders + suspense | Missing | P1 |
| **Caching** | None | Automatic caching with invalidation | Missing | P1 |
| **Request Deduplication** | None | Automatic deduplication | Missing | P2 |

**Current Data Flow Issues:**
```javascript
// CURRENT: No caching, no error handling, no loading states
async function loadConversations() {
    try {
        const res = await fetch('/api/conversations?limit=20');
        const data = await res.json();
        // Direct DOM manipulation, no loading state
        document.getElementById('conversationList').innerHTML = /* ... */;
    } catch (e) {
        console.error('Load error:', e);
        // No user feedback
    }
}

// TARGET: TanStack Query with caching, loading, errors
function useConversations(filters) {
  return useQuery({
    queryKey: ['conversations', filters],
    queryFn: () => api.getConversations(filters),
    staleTime: 5000,
    refetchInterval: 10000,
  })
}

function ConversationList() {
  const { data, isLoading, error } = useConversations(filters)
  
  if (isLoading) return <SkeletonList />
  if (error) return <ErrorAlert error={error} />
  
  return <VirtualList data={data} />
}
```

### 1.3 API Integration

| Aspect | Current State | Target State | Gap | Priority |
|--------|--------------|--------------|-----|----------|
| **API Client** | Inline fetch() calls | Axios with interceptors | New abstraction | P0 |
| **Request Logging** | None | Console + network inspector | Missing | P0 |
| **Response Logging** | None | Console + network inspector | Missing | P0 |
| **Error Interception** | None | Global error handler | Missing | P0 |
| **Request Retry** | None | Automatic retry logic | Missing | P1 |
| **Request Deduplication** | None | Automatic | Missing | P1 |
| **API Types** | None | TypeScript interfaces | Missing | P0 |

**Current API Issues:**
```javascript
// CURRENT: No abstraction, no logging, no error handling
async function startCapture() {
    try {
        const res = await fetch('/api/start', { method: 'POST' });
        if (res.ok) {
            alert('[OK] Capture started!');
            refreshStatus();
        } else {
            const err = await res.json();
            alert('[Error] Failed: ' + (err.detail || 'Unknown error'));
        }
    } catch (e) {
        alert('[Error] Error: ' + e.message);
    }
}

// TARGET: Axios client with interceptors, logging, typed errors
const apiClient = axios.create({
  baseURL: '/api',
  timeout: 30000,
})

apiClient.interceptors.request.use((config) => {
  console.log('[API Request]', config)
  return config
})

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    toast.error(`API Error: ${error.message}`)
    return Promise.reject(error)
  }
)

export const api = {
  startCapture: () => apiClient.post('/start'),
  stopCapture: () => apiClient.post('/stop'),
  // ...
}
```

---

## 2. Feature Gap Analysis

### 2.1 System Visibility

| Feature | Current | Target | Gap | Effort |
|---------|---------|--------|-----|--------|
| Capture status | ✓ Basic | ✓ Enhanced + PID + uptime | Minor | Low |
| Certificate status | ✓ Basic | ✓ Detailed + expiry + hash | Minor | Low |
| Database stats | ✓ Basic count | ✓ Size + health + growth rate | Medium | Medium |
| Proxy status | ✗ Missing | ✓ Listening + connections + errors | **Missing** | Medium |
| System resources | ✗ Missing | ✓ CPU + memory + disk | **Missing** | Medium |
| Network throughput | ✗ Missing | ✓ Requests/sec + bandwidth | **Missing** | Medium |
| Real-time feed | ✗ Missing | ✓ WebSocket live feed | **Missing** | High |

### 2.2 Conversation Management

| Feature | Current | Target | Gap | Effort |
|---------|---------|--------|-----|--------|
| List conversations | ✓ Last 20 | ✓ Paginated + sorted + filtered | Medium | Medium |
| Search | ✓ Basic | ✓ Advanced + saved filters | Medium | Medium |
| View details | ✓ Modal | ✓ Multi-tab detail view | Medium | Medium |
| Filtering | ✗ Missing | ✓ Provider + model + date + confidence | **Missing** | Medium |
| Sorting | ✗ Missing | ✓ Multi-column sorting | **Missing** | Low |
| Bulk actions | ✗ Missing | ✓ Delete + export + tag | **Missing** | Medium |
| Tagging | ✗ Missing | ✓ Full tag management | **Missing** | High |
| Notes | ✗ Missing | ✓ User annotations | **Missing** | Medium |
| Flagging | ✗ Missing | ✓ Flag important conversations | **Missing** | Low |
| Export single | ✗ Missing | ✓ Copy + download | **Missing** | Low |

### 2.3 Analytics

| Feature | Current | Target | Gap | Effort |
|---------|---------|--------|-----|--------|
| Basic stats | ✓ Count | ✓ Enhanced with trends | Minor | Low |
| Time-series charts | ✗ Missing | ✓ Multiple chart types | **Missing** | High |
| Provider distribution | ✗ Missing | ✓ Pie + bar charts | **Missing** | Medium |
| Token usage | ✗ Missing | ✓ Tracking + trends | **Missing** | High |
| Cost estimation | ✗ Missing | ✓ With API key config | **Missing** | High |
| Insights | ✗ Missing | ✓ AI-generated insights | **Missing** | High |
| Confidence distribution | ✗ Missing | ✓ Histogram | **Missing** | Medium |

### 2.4 Configuration

| Feature | Current | Target | Gap | Effort |
|---------|---------|--------|-----|--------|
| Settings UI | ✗ Missing | ✓ Full settings page | **Missing** | High |
| Capture config | ✗ Missing | ✓ Port + host + mode | **Missing** | Medium |
| Detection config | ✗ Missing | ✓ Threshold + domains | **Missing** | Medium |
| Storage config | ✗ Missing | ✓ Retention + backup | **Missing** | Medium |
| Display config | ✗ Missing | ✓ Theme + density | **Missing** | Medium |
| Live updates | ✗ Missing | ✓ Apply without restart | **Missing** | High |
| Config validation | ✗ Missing | ✓ Schema validation | **Missing** | Medium |

### 2.5 Debugging & Diagnostics

| Feature | Current | Target | Gap | Effort |
|---------|---------|--------|-----|--------|
| Error display | ✗ Missing | ✓ Error boundaries + stack traces | **Missing** | Medium |
| Log viewer | ✗ Missing | ✓ Filterable + searchable | **Missing** | High |
| Network inspector | ✗ Missing | ✓ Request/response viewer | **Missing** | High |
| State inspector | ✗ Missing | ✓ Redux DevTools integration | **Missing** | Medium |
| Performance monitor | ✗ Missing | ✓ FPS + memory + renders | **Missing** | Medium |
| Health checks | ✗ Missing | ✓ Component health status | **Missing** | Medium |
| Signal breakdown | ✗ Missing | ✓ Classification visualization | **Missing** | High |

---

## 3. Technical Debt Analysis

### 3.1 Code Quality Issues

**Current Code:**
```javascript
// GLOBAL STATE - No encapsulation
let refreshTimer = null;
let conversations = [];

// DIRECT DOM MANIPULATION - No component model
document.getElementById('statConversations').textContent = data.stats.total_conversations || 0;

// NO ERROR BOUNDARIES - Unhandled errors crash entire UI
async function refreshStatus() {
    try {
        const res = await fetch('/api/status');
        // ...
    } catch (e) {
        console.error('Status error:', e);
        // Silent failure, no user feedback
    }
}

// NO TYPE SAFETY - Runtime errors possible
function formatTime(isoString) {
    if (!isoString) return '';
    const d = new Date(isoString);
    return d.toLocaleString();
}
// What if isoString is not a string? What if it's invalid?
```

**Issues:**
1. ❌ No type safety (TypeScript needed)
2. ❌ Direct DOM manipulation (React components needed)
3. ❌ Global state (state management needed)
4. ❌ No error boundaries (error handling needed)
5. ❌ No component reusability (component library needed)
6. ❌ No testing (test framework needed)
7. ❌ No linting (ESLint needed)
8. ❌ No formatting (Prettier needed)

### 3.2 Performance Issues

| Issue | Current | Impact | Target |
|-------|---------|--------|--------|
| **Rendering** | Full DOM rebuild | Slow with large lists | Virtual rendering |
| **Data Fetching** | Poll every 5s | Wasteful, stale data | WebSocket + smart caching |
| **Memory** | No cleanup | Memory leaks | Proper lifecycle management |
| **Bundle Size** | Single 800-line file | Slow initial load | Code-splitting |
| **List Performance** | Renders all items | Slow with 1000+ items | Virtualization |

### 3.3 Maintainability Issues

| Issue | Current Risk | Target Mitigation |
|-------|-------------|-------------------|
| **Single File** | High - Hard to navigate | Component-based architecture |
| **No Types** | High - Runtime errors | TypeScript with strict mode |
| **No Tests** | High - Regression risk | Vitest + React Testing Library |
| **No Documentation** | High - Knowledge loss | JSDoc + README |
| **No Code Review** | Medium - Quality issues | ESLint + Prettier + PR reviews |
| **No CI/CD** | Medium - Manual deployment | GitHub Actions |

---

## 4. Missing API Endpoints

### 4.1 System State Endpoints (Missing)

```python
# NEEDED BUT NOT IMPLEMENTED:

# Full system state
GET /api/state/system
# Returns: { capture, proxy, certificate, database, system_resources }

# Individual state endpoints
GET /api/state/capture
GET /api/state/proxy
GET /api/state/certificate
GET /api/state/database

# Real-time WebSocket
WS /api/ws/state
# Events: system.status, traffic.captured, error.occurred
```

### 4.2 Analytics Endpoints (Missing)

```python
# NEEDED BUT NOT IMPLEMENTED:

# Time-series data
GET /api/analytics/timeseries?range=7d&interval=hourly

# Provider distribution
GET /api/analytics/provider-distribution

# Token usage
GET /api/analytics/token-usage

# Cost estimation
GET /api/analytics/cost-estimate?provider_api_keys={}

# AI-generated insights
GET /api/analytics/insights

# Confidence distribution
GET /api/analytics/confidence-distribution
```

### 4.3 Enhanced Conversation Endpoints (Missing)

```python
# NEEDED BUT NOT IMPLEMENTED:

# Paginated + filtered + sorted
GET /api/conversations?page=1&limit=50&sort=timestamp&order=desc
GET /api/conversations?provider=openai&model=gpt-4&from=2024-01-01&to=2024-03-27
GET /api/conversations?confidence_min=0.8&flagged=true

# Bulk operations
POST /api/conversations/bulk-delete
POST /api/conversations/bulk-export

# Individual updates
PUT /api/conversations/{id}/tags
PUT /api/conversations/{id}/notes
PUT /api/conversations/{id}/flag
DELETE /api/conversations/{id}
```

### 4.4 Settings Endpoints (Missing)

```python
# NEEDED BUT NOT IMPLEMENTED:

GET /api/settings
PUT /api/settings
GET /api/settings/schema  # JSON schema for validation
POST /api/settings/reset
```

### 4.5 Tags Endpoints (Missing)

```python
# NEEDED BUT NOT IMPLEMENTED:

GET /api/tags
POST /api/tags
PUT /api/tags/{id}
DELETE /api/tags/{id}
```

### 4.6 Logs & Diagnostics Endpoints (Missing)

```python
# NEEDED BUT NOT IMPLEMENTED:

# Log retrieval
GET /api/logs?level=INFO&limit=100&component=Proxy

# Log streaming (SSE)
GET /api/logs/stream

# Health checks
GET /api/diagnostics/health
GET /api/diagnostics/report
POST /api/diagnostics/run-check
```

### 4.7 Export Endpoints (Missing)

```python
# NEEDED BUT NOT IMPLEMENTED:

POST /api/export
GET /api/export/history
GET /api/export/{id}/download
DELETE /api/export/{id}
```

---

## 5. Database Schema Gaps

### 5.1 Missing Tables

```sql
-- MISSING: User preferences
CREATE TABLE IF NOT EXISTS user_preferences (
    key TEXT PRIMARY KEY,
    value TEXT,  -- JSON
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- MISSING: Tags
CREATE TABLE IF NOT EXISTS tags (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    color TEXT DEFAULT '#60a5fa',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- MISSING: Conversation tags (many-to-many)
CREATE TABLE IF NOT EXISTS conversation_tags (
    conversation_id TEXT NOT NULL,
    tag_id INTEGER NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (conversation_id, tag_id),
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
);

-- MISSING: Export history
CREATE TABLE IF NOT EXISTS export_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    format TEXT NOT NULL,
    filters TEXT,  -- JSON
    file_path TEXT,
    file_size INTEGER,
    conversation_count INTEGER,
    status TEXT DEFAULT 'pending',
    error_message TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    completed_at TEXT
);

-- MISSING: Usage statistics cache
CREATE TABLE IF NOT EXISTS stats_cache (
    key TEXT PRIMARY KEY,
    value TEXT,  -- JSON
    computed_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- MISSING: User notes
CREATE TABLE IF NOT EXISTS conversation_notes (
    conversation_id TEXT PRIMARY KEY,
    notes TEXT,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);
```

---

## 6. Responsive Design Gaps

### 6.1 Current State

```css
/* CURRENT: Fixed widths, no responsive design */
.container { max-width: 1400px; margin: 0 auto; padding: 2rem; }
.stats-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
    gap: 1rem;
}
/* No mobile optimization */
/* No tablet optimization */
/* No touch-friendly UI */
```

### 6.2 Target State

```css
/* TARGET: Mobile-first responsive design */
/* Breakpoints: sm: 640px, md: 768px, lg: 1024px, xl: 1280px, 2xl: 1536px */

/* Mobile (< 640px): Single column */
.stats-grid {
    grid-template-columns: 1fr;
}

/* Tablet (768px - 1024px): 2-3 columns */
@media (min-width: 768px) {
    .stats-grid {
        grid-template-columns: repeat(2, 1fr);
    }
}

/* Desktop (> 1024px): 6 columns */
@media (min-width: 1024px) {
    .stats-grid {
        grid-template-columns: repeat(6, 1fr);
    }
}

/* Touch-friendly: Minimum 44x44px touch targets */
.btn {
    min-height: 44px;
    min-width: 44px;
}
```

---

## 7. Security Gaps

| Issue | Current | Target | Risk |
|-------|---------|--------|------|
| **XSS Protection** | ✗ Missing (innerHTML) | React escaping + DOMPurify | High |
| **CSRF Protection** | ✗ Missing | CSRF tokens | Medium |
| **Input Validation** | ✗ Missing | Zod schema validation | High |
| **API Authentication** | ✗ Missing | Optional auth layer | Low |
| **Sensitive Data** | ✗ Exposed in code | Environment variables | Medium |

---

## 8. Accessibility Gaps

| Feature | Current | Target | WCAG Level |
|---------|---------|--------|------------|
| **Keyboard Navigation** | ✗ Partial | ✓ Full support | A |
| **Screen Reader** | ✗ No ARIA labels | ✓ ARIA labels | A |
| **Focus Management** | ✗ Missing | ✓ Visible focus indicators | A |
| **Color Contrast** | ? Unknown | ✓ WCAG AA compliant | AA |
| **Reduced Motion** | ✗ Missing | ✓ Respects preference | AA |
| **Error Messages** | ✗ Generic | ✓ Clear, descriptive | A |

---

## 9. Summary: Critical Gaps

### P0 (Must Have - Blocks Development)

1. **React + TypeScript setup** - Complete rewrite of frontend
2. **State management (Zustand)** - Proper state architecture
3. **API client with interceptors** - Request/response logging
4. **WebSocket support** - Real-time updates
5. **TanStack Query** - Data fetching with caching
6. **TanStack Table** - Advanced conversation browser
7. **Error boundaries** - Graceful error handling
8. **Basic routing** - Multi-page navigation

### P1 (Should Have - Core Features)

1. **Network inspector** - Request/response visualization
2. **Real-time activity feed** - Live traffic monitoring
3. **Analytics charts** - Time-series + distribution
4. **Settings page** - Configuration management
5. **Tagging system** - Conversation organization
6. **Export functionality** - Data export
7. **Log viewer** - System diagnostics
8. **Responsive design** - Mobile/tablet support

### P2 (Nice to Have - Polish)

1. **Performance monitor** - FPS + memory tracking
2. **AI insights** - Generated insights
3. **Cost estimation** - API cost tracking
4. **Bulk operations** - Multi-select actions
5. **Saved filters** - Filter presets
6. **Scheduled exports** - Automated exports
7. **PWA support** - Installable app
8. **Keyboard shortcuts** - Power user features

---

## 10. Migration Strategy

### Phase 0: Preparation (1 day)
- [ ] Set up new React project structure
- [ ] Configure Vite, TypeScript, Tailwind
- [ ] Install dependencies
- [ ] Set up ESLint, Prettier

### Phase 1: Core Infrastructure (2-3 days)
- [ ] Create component library (shadcn/ui)
- [ ] Implement state management (Zustand)
- [ ] Set up API client with interceptors
- [ ] Implement WebSocket client
- [ ] Create layout components (Header, Sidebar)

### Phase 2: Feature Migration (3-4 days)
- [ ] Migrate dashboard (status, stats)
- [ ] Migrate conversation browser
- [ ] Migrate certificate management
- [ ] Migrate capture controls

### Phase 3: New Features (3-4 days)
- [ ] Implement network inspector
- [ ] Implement analytics charts
- [ ] Implement settings page
- [ ] Implement tagging system

### Phase 4: Polish (2-3 days)
- [ ] Responsive design
- [ ] Error handling
- [ ] Loading states
- [ ] Performance optimization

### Phase 5: Testing & Launch (1-2 days)
- [ ] Write tests
- [ ] User testing
- [ ] Bug fixes
- [ ] Documentation

**Total Estimated Time:** 12-17 days

---

**Document Version:** 1.0
**Created:** 2026-03-27
**Status:** Ready for Review
**Next Steps:** Begin Phase 0 - Project Setup
