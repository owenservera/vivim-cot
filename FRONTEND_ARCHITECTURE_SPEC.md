# AITK WebUI Frontend Architecture Specification

## Executive Summary

**Decision:** Build a **React + Vite + TypeScript** application with a **monorepo-style structure** optimized for debugging, network visibility, and real-time system introspection.

**Rationale:** This is a **developer tool** first, not a consumer app. We need:
- Heavy state introspection (Redux DevTools)
- Complex data tables (TanStack Table)
- Real-time WebSocket handling
- Network request inspection
- Component debugging capabilities
- Hot module replacement for rapid iteration

---

## 1. Technology Stack

### Core Stack

```json
{
  "runtime": "Node.js 20+ (for dev server)",
  "framework": "React 18.2+",
  "build_tool": "Vite 5+",
  "language": "TypeScript 5.3+",
  "styling": "Tailwind CSS 3.4+ + CSS Modules",
  "ui_components": "shadcn/ui (Radix UI primitives)",
  "state_management": "Zustand + Redux DevTools",
  "server_state": "TanStack Query (React Query)",
  "real_time": "Native WebSocket + custom hooks",
  "routing": "React Router 6+",
  "forms": "React Hook Form + Zod validation"
}
```

### Data Visualization

```json
{
  "charts": "Recharts + Visx (for custom visualizations)",
  "tables": "TanStack Table (headless UI for complex tables)",
  "virtualization": "TanStack Virtual (for large lists)",
  "json_viewer": "react-json-view (for request/response inspection)",
  "syntax_highlighting": "PrismJS or Highlight.js"
}
```

### Developer Experience

```json
{
  "linting": "ESLint + eslint-plugin-react-hooks",
  "formatting": "Prettier",
  "type_checking": "tsc --noEmit",
  "testing": "Vitest + React Testing Library",
  "e2e": "Playwright",
  "bundle_analysis": "rollup-plugin-visualizer",
  "debugging": "Redux DevTools, React DevTools, Why Did You Render"
}
```

### Network & Debugging

```json
{
  "http_client": "Axios (with interceptors for logging)",
  "websocket": "Custom hook with auto-reconnect",
  "api_client": "OpenAPI-generated client (if we add spec)",
  "request_inspection": "Custom network inspector component",
  "error_tracking": "Custom error boundary with stack traces"
}
```

---

## 2. Why This Stack?

### React (vs Vue/Svelte/Alpine)

**Pros for our use case:**
- **Redux DevTools integration** - Time-travel debugging for state
- **Component DevTools** - Inspect component tree, props, state
- **Rich ecosystem** - Best-in-class table, chart, and form libraries
- **TypeScript support** - Best-in-class type inference
- **Performance profiling** - Built-in React DevTools profiler
- **Large talent pool** - Easy to find developers familiar with stack

**Cons:**
- More boilerplate than Vue/Svelte
- Larger bundle size (mitigated by code-splitting)

### Vite (vs Webpack/CRA)

**Pros:**
- **Instant HMR** - Critical for rapid UI iteration
- **Fast cold starts** - < 1s dev server startup
- **Built-in TypeScript** - No configuration needed
- **ESM native** - Modern bundling, better tree-shaking
- **Plugin ecosystem** - Easy to extend
- **Bundle analysis** - Built-in visualization

### Zustand (vs Redux/Context/Jotai)

**Pros:**
- **Minimal boilerplate** - No actions, reducers, providers
- **Redux DevTools support** - Full time-travel debugging
- **TypeScript-first** - Excellent type inference
- **Small bundle** - ~1KB gzipped
- **Middleware support** - Easy to add logging, persistence
- **No provider wrapping** - Use anywhere in component tree

**Example:**
```typescript
// stores/systemStore.ts
import { create } from 'zustand'
import { devtools, persist } from 'zustand/middleware'

interface SystemState {
  capture: {
    isRunning: boolean
    pid: number | null
    startTime: string | null
    mode: 'proxy' | 'windivert'
  }
  proxy: {
    isListening: boolean
    port: number
    activeConnections: number
    totalRequests: number
  }
  certificate: {
    isInstalled: boolean
    expiresAt: string | null
    hashMatch: boolean
  }
  // Actions
  setCaptureRunning: (running: boolean) => void
  updateProxyStats: (stats: ProxyStats) => void
  // ...
}

export const useSystemStore = create<SystemState>()(
  devtools(
    persist(
      (set, get) => ({
        capture: { isRunning: false, pid: null, startTime: null, mode: 'proxy' },
        proxy: { isListening: false, port: 9876, activeConnections: 0, totalRequests: 0 },
        certificate: { isInstalled: false, expiresAt: null, hashMatch: false },
        
        setCaptureRunning: (running) => set({ capture: { ...get().capture, isRunning: running } }),
        updateProxyStats: (stats) => set({ proxy: { ...get().proxy, ...stats } }),
      }),
      { name: 'aitk-system' }
    )
  )
)
```

### TanStack Table (vs Material Table/AG Grid)

**Pros:**
- **Headless** - Full control over rendering (critical for custom design)
- **Type-safe** - Excellent TypeScript support
- **Feature-complete** - Sorting, filtering, pagination, grouping, aggregation
- **Virtualization support** - Handle 10,000+ rows smoothly
- **Custom cell renderers** - Critical for request/response inspection
- **Column resizing** - Built-in
- **Row selection** - Multi-select, checkbox selection

**Example:**
```typescript
// components/conversations/ConversationTable.tsx
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  getFilteredRowModel,
  getPaginationRowModel,
  flexRender,
} from '@tanstack/react-table'

export function ConversationTable({ data }: { data: Conversation[] }) {
  const [sorting, setSorting] = useState<SortingState>([])
  const [filters, setFilters] = useState<ColumnFiltersState>([])
  
  const columns = useMemo<ColumnDef<Conversation>[]>(() => [
    {
      id: 'select',
      header: ({ table }) => (
        <Checkbox
          checked={table.getIsAllPageRowsSelected()}
          onCheckedChange={(value) => table.toggleAllPageRowsSelected(!!value)}
        />
      ),
      cell: ({ row }) => (
        <Checkbox
          checked={row.getIsSelected()}
          onCheckedChange={(value) => row.toggleSelected(!!value)}
        />
      ),
    },
    {
      accessorKey: 'timestamp',
      header: ({ column }) => (
        <Button variant="ghost" onClick={() => column.toggleSorting(column.getIsSorted() === 'asc')}>
          Time {column.getIsSorted() === 'asc' ? '↑' : '↓'}
        </Button>
      ),
      cell: ({ getValue }) => formatDateTime(getValue<string>()),
    },
    {
      accessorKey: 'provider',
      header: 'Provider',
      cell: ({ getValue }) => <ProviderBadge provider={getValue<string>()} />,
      filterFn: 'includesString',
    },
    {
      accessorKey: 'prompt_text',
      header: 'Preview',
      cell: ({ getValue }) => (
        <div className="truncate max-w-md">{getValue<string>()}</div>
      ),
    },
    {
      accessorKey: 'confidence',
      header: 'Confidence',
      cell: ({ getValue }) => (
        <ConfidenceMeter value={getValue<number>()} />
      ),
    },
    {
      id: 'actions',
      cell: ({ row }) => (
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost">⋮</Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent>
            <DropdownMenuItem onClick={() => viewConversation(row.original.id)}>
              View Details
            </DropdownMenuItem>
            <DropdownMenuItem onClick={() => copyPrompt(row.original)}>
              Copy Prompt
            </DropdownMenuItem>
            <DropdownMenuItem onClick={() => flagConversation(row.original.id)}>
              Flag
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={() => deleteConversation(row.original.id)}>
              Delete
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      ),
    },
  ], [])

  const table = useReactTable({
    data,
    columns,
    state: { sorting, columnFilters: filters },
    onSortingChange: setSorting,
    onColumnFiltersChange: setFilters,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
    getFilteredRowModel: getFilteredRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
  })

  return (
    <div className="border rounded-lg">
      <Table>
        <TableHeader>
          {table.getHeaderGroups().map((headerGroup) => (
            <TableRow key={headerGroup.id}>
              {headerGroup.headers.map((header) => (
                <TableHead key={header.id}>
                  {flexRender(header.column.columnDef.header, header.getContext())}
                </TableHead>
              ))}
            </TableRow>
          ))}
        </TableHeader>
        <TableBody>
          {table.getRowModel().rows?.length ? (
            table.getRowModel().rows.map((row) => (
              <TableRow key={row.id}>
                {row.getVisibleCells().map((cell) => (
                  <TableCell key={cell.id}>
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </TableCell>
                ))}
              </TableRow>
            ))
          ) : (
            <TableRow>
              <TableCell colSpan={columns.length} className="h-24 text-center">
                No conversations captured yet.
              </TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>
      <Pagination table={table} />
    </div>
  )
}
```

### TanStack Query (vs SWR/axios)

**Pros:**
- **Caching** - Automatic request deduplication and caching
- **Background refetch** - Keep data fresh without user action
- **Optimistic updates** - Instant UI feedback
- **Error handling** - Built-in retry logic
- **DevTools** - Inspect queries, mutations, cache
- **Infinite queries** - Pagination support

**Example:**
```typescript
// hooks/useConversations.ts
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '@/lib/api'

export function useConversations(filters: ConversationFilters) {
  return useQuery({
    queryKey: ['conversations', filters],
    queryFn: () => api.getConversations(filters),
    staleTime: 5000, // Refetch after 5s
    refetchInterval: 10000, // Background refetch every 10s
  })
}

export function useFlagConversation() {
  const queryClient = useQueryClient()
  
  return useMutation({
    mutationFn: ({ id, flagged }: { id: string; flagged: boolean }) =>
      api.flagConversation(id, flagged),
    onSuccess: () => {
      // Invalidate and refetch
      queryClient.invalidateQueries({ queryKey: ['conversations'] })
    },
  })
}
```

---

## 3. Project Structure

```
webui/
├── package.json
├── tsconfig.json
├── vite.config.ts
├── tailwind.config.js
├── postcss.config.js
├── index.html
│
├── src/
│   ├── main.tsx              # Entry point
│   ├── App.tsx               # Root component
│   │
│   ├── components/           # React components
│   │   ├── ui/               # Base UI components (shadcn)
│   │   │   ├── button.tsx
│   │   │   ├── card.tsx
│   │   │   ├── table.tsx
│   │   │   ├── dialog.tsx
│   │   │   ├── dropdown-menu.tsx
│   │   │   ├── toast.tsx
│   │   │   ├── skeleton.tsx
│   │   │   ├── badge.tsx
│   │   │   ├── tabs.tsx
│   │   │   ├── scroll-area.tsx
│   │   │   ├── select.tsx
│   │   │   ├── input.tsx
│   │   │   ├── slider.tsx
│   │   │   ├── switch.tsx
│   │   │   └── ...
│   │   │
│   │   ├── layout/           # Layout components
│   │   │   ├── header.tsx
│   │   │   ├── sidebar.tsx
│   │   │   ├── status-bar.tsx
│   │   │   ├── page-layout.tsx
│   │   │   └── ...
│   │   │
│   │   ├── dashboard/        # Dashboard components
│   │   │   ├── stat-card.tsx
│   │   │   ├── activity-feed.tsx
│   │   │   ├── time-series-chart.tsx
│   │   │   ├── provider-distribution.tsx
│   │   │   └── ...
│   │   │
│   │   ├── conversations/    # Conversation components
│   │   │   ├── conversation-table.tsx
│   │   │   ├── conversation-detail.tsx
│   │   │   ├── conversation-filters.tsx
│   │   │   ├── bulk-actions.tsx
│   │   │   └── ...
│   │   │
│   │   ├── network/          # Network inspection components
│   │   │   ├── request-viewer.tsx
│   │   │   ├── response-viewer.tsx
│   │   │   ├── headers-table.tsx
│   │   │   ├── signal-breakdown.tsx
│   │   │   └── ...
│   │   │
│   │   ├── analytics/        # Analytics components
│   │   │   ├── time-range-picker.tsx
│   │   │   ├── provider-chart.tsx
│   │   │   ├── token-usage-chart.tsx
│   │   │   └── ...
│   │   │
│   │   ├── settings/         # Settings components
│   │   │   ├── settings-layout.tsx
│   │   │   ├── settings-section.tsx
│   │   │   └── ...
│   │   │
│   │   └── diagnostics/      # Diagnostics components
│   │       ├── health-status.tsx
│   │       ├── log-viewer.tsx
│   │       └── ...
│   │
│   ├── pages/                # Page components (route-level)
│   │   ├── dashboard.tsx
│   │   ├── conversations.tsx
│   │   ├── analytics.tsx
│   │   ├── providers.tsx
│   │   ├── tags.tsx
│   │   ├── settings.tsx
│   │   ├── diagnostics.tsx
│   │   └── ...
│   │
│   ├── hooks/                # Custom React hooks
│   │   ├── use-system-state.ts
│   │   ├── use-websocket.ts
│   │   ├── use-conversations.ts
│   │   ├── use-analytics.ts
│   │   ├── use-settings.ts
│   │   ├── use-toast.ts
│   │   └── ...
│   │
│   ├── stores/               # Zustand stores
│   │   ├── system-store.ts
│   │   ├── conversation-store.ts
│   │   ├── settings-store.ts
│   │   ├── ui-store.ts
│   │   └── ...
│   │
│   ├── lib/                  # Utilities and libraries
│   │   ├── api.ts            # API client (axios instance)
│   │   ├── websocket.ts      # WebSocket client
│   │   ├── utils.ts          # General utilities
│   │   ├── formatters.ts     # Date, number, size formatters
│   │   └── ...
│   │
│   ├── types/                # TypeScript types
│   │   ├── api.ts            # API request/response types
│   │   ├── conversation.ts   # Conversation types
│   │   ├── system.ts         # System state types
│   │   └── ...
│   │
│   ├── config/               # Configuration
│   │   ├── routes.tsx        # Route definitions
│   │   ├── constants.ts      # App constants
│   │   └── ...
│   │
│   └── styles/               # Styles
│       ├── globals.css       # Global styles
│       ├── components/       # Component-specific CSS modules
│       └── ...
│
├── public/                   # Static assets
│   ├── favicon.ico
│   └── ...
│
├── tests/                    # Tests
│   ├── components/           # Component tests
│   ├── hooks/                # Hook tests
│   ├── e2e/                  # E2E tests
│   └── ...
│
└── docs/                     # Documentation
    ├── architecture.md
    ├── components.md
    └── ...
```

---

## 4. Network Visibility Architecture

### 4.1 Network Inspector Panel

A **Chrome DevTools-style** network inspector for real-time traffic analysis:

```typescript
// components/network/NetworkInspector.tsx
import { useWebSocket } from '@/hooks/use-websocket'
import { useNetworkStore } from '@/stores/network-store'

export function NetworkInspector() {
  const { requests, filters, selectedRequest } = useNetworkStore()
  
  return (
    <div className="grid grid-cols-3 gap-4 h-[600px]">
      {/* Request List */}
      <div className="col-span-1 border rounded-lg overflow-hidden">
        <NetworkFilters />
        <VirtualList
          items={filteredRequests}
          itemHeight={40}
          renderItem={(request) => (
            <NetworkRequestItem
              request={request}
              isSelected={selectedRequest?.id === request.id}
              onClick={() => selectRequest(request)}
            />
          )}
        />
      </div>
      
      {/* Request Detail */}
      <div className="col-span-2 border rounded-lg overflow-hidden">
        {selectedRequest ? (
          <RequestDetail request={selectedRequest} />
        ) : (
          <div className="flex items-center justify-center h-full text-gray-500">
            Select a request to view details
          </div>
        )}
      </div>
    </div>
  )
}

// components/network/RequestDetail.tsx
export function RequestDetail({ request }: { request: NetworkRequest }) {
  const [activeTab, setActiveTab] = useState<'headers' | 'payload' | 'response' | 'signals'>('headers')
  
  return (
    <div className="flex flex-col h-full">
      <Tabs value={activeTab} onValueChange={setActiveTab}>
        <TabsList>
          <TabsTrigger value="headers">Headers</TabsTrigger>
          <TabsTrigger value="payload">Request Payload</TabsTrigger>
          <TabsTrigger value="response">Response</TabsTrigger>
          <TabsTrigger value="signals">Classification Signals</TabsTrigger>
        </TabsList>
        
        <TabsContent value="headers">
          <HeadersTable headers={request.headers} />
        </TabsContent>
        
        <TabsContent value="payload">
          <JsonViewer
            data={request.body}
            collapsed={2}
            enableClipboard
            displayObjectSize
          />
        </TabsContent>
        
        <TabsContent value="response">
          <JsonViewer
            data={request.response}
            collapsed={2}
            enableClipboard
            displayObjectSize
          />
        </TabsContent>
        
        <TabsContent value="signals">
          <SignalBreakdown signals={request.signals} confidence={request.confidence} />
        </TabsContent>
      </Tabs>
    </div>
  )
}

// components/network/SignalBreakdown.tsx
export function SignalBreakdown({ signals, confidence }: { signals: Signal[]; confidence: number }) {
  return (
    <div className="p-4 space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold">Classification Signals</h3>
        <Badge variant={confidence > 0.8 ? 'success' : confidence > 0.5 ? 'warning' : 'danger'}>
          Confidence: {(confidence * 100).toFixed(0)}%
        </Badge>
      </div>
      
      <div className="space-y-2">
        {signals.map((signal) => (
          <div
            key={signal.id}
            className="flex items-center justify-between p-3 bg-gray-50 rounded-lg"
          >
            <div className="flex items-center gap-3">
              <CheckCircle2
                className={signal.matched ? 'text-green-500' : 'text-gray-400'}
              />
              <div>
                <div className="font-medium">{signal.name}</div>
                <div className="text-sm text-gray-500">{signal.description}</div>
              </div>
            </div>
            <div className="text-sm text-gray-500">
              +{signal.score} points
            </div>
          </div>
        ))}
      </div>
      
      <div className="pt-4 border-t">
        <div className="text-sm text-gray-500">
          Total Score: {signals.filter(s => s.matched).reduce((sum, s) => sum + s.score, 0)} points
        </div>
      </div>
    </div>
  )
}
```

### 4.2 Real-Time Traffic Feed

```typescript
// components/dashboard/ActivityFeed.tsx
import { useWebSocket } from '@/hooks/use-websocket'
import { VirtualList } from '@/components/ui/virtual-list'

export function ActivityFeed() {
  const [paused, setPaused] = useState(false)
  const { events } = useWebSocket()
  const feedRef = useRef<HTMLDivElement>(null)
  
  // Auto-scroll to bottom when new events arrive
  useEffect(() => {
    if (!paused && feedRef.current) {
      feedRef.current.scrollTop = feedRef.current.scrollHeight
    }
  }, [events, paused])
  
  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <CardTitle>Live Traffic Feed</CardTitle>
          <div className="flex items-center gap-2">
            <Button
              variant={paused ? 'default' : 'outline'}
              size="sm"
              onClick={() => setPaused(!paused)}
            >
              {paused ? '▶ Resume' : '⏸ Pause'}
            </Button>
            <Button variant="outline" size="sm" onClick={() => clearFeed()}>
              Clear
            </Button>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <div ref={feedRef} className="h-[400px] overflow-y-auto font-mono text-sm">
          {events.length === 0 ? (
            <div className="text-center text-gray-500 py-8">
              Waiting for traffic...
            </div>
          ) : (
            <VirtualList
              items={events}
              itemHeight={32}
              overscan={20}
              renderItem={(event) => (
                <div
                  key={event.id}
                  className="flex items-center gap-3 px-3 py-2 hover:bg-gray-50 border-b"
                >
                  <span className="text-gray-500 w-20">
                    {formatTime(event.timestamp)}
                  </span>
                  <ProviderBadge provider={event.provider} />
                  <span className="flex-1 truncate">{event.host}</span>
                  <span className="text-gray-500">{formatSize(event.size)}</span>
                  <ConfidenceMeter value={event.confidence} />
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => viewRequest(event.requestId)}
                  >
                    Inspect
                  </Button>
                </div>
              )}
            />
          )}
        </div>
      </CardContent>
    </Card>
  )
}
```

---

## 5. Debugging Capabilities

### 5.1 State Inspector

```typescript
// components/debug/StateInspector.tsx
import { useStore } from 'zustand'
import { useSystemStore } from '@/stores/system-store'

export function StateInspector() {
  const systemState = useStore(useSystemStore, (state) => state)
  
  return (
    <Card>
      <CardHeader>
        <CardTitle>State Inspector</CardTitle>
        <CardDescription>
          Real-time state visualization (Redux DevTools integration enabled)
        </CardDescription>
      </CardHeader>
      <CardContent>
        <Tabs defaultValue="system">
          <TabsList>
            <TabsTrigger value="system">System</TabsTrigger>
            <TabsTrigger value="conversations">Conversations</TabsTrigger>
            <TabsTrigger value="settings">Settings</TabsTrigger>
            <TabsTrigger value="actions">Recent Actions</TabsTrigger>
          </TabsList>
          
          <TabsContent value="system">
            <JsonViewer
              data={systemState}
              collapsed={3}
              enableClipboard
              displayObjectSize
              theme="chromeDark"
            />
          </TabsContent>
          
          <TabsContent value="actions">
            <ActionLog />
          </TabsContent>
        </Tabs>
      </CardContent>
    </Card>
  )
}
```

### 5.2 Action Logger

```typescript
// stores/middleware/action-logger.ts
import { devtools } from 'zustand/middleware'

// Custom middleware to log actions
export const actionLogger = (config: any, name: string) => {
  return devtools(
    (set, get, api) => {
      const loggedSet: any = (partial: any, replace?: boolean | undefined) => {
        const nextState = typeof partial === 'function' 
          ? partial(get()) 
          : partial
        
        console.log(`[${name}] Action:`, {
          timestamp: new Date().toISOString(),
          previousState: get(),
          nextState,
          replace,
        })
        
        set(partial, replace)
      }
      
      return config(loggedSet, get, api)
    },
    { name }
  )
}
```

### 5.3 Error Boundary

```typescript
// components/error/ErrorBoundary.tsx
import { Component, ErrorInfo, ReactNode } from 'react'

interface Props {
  children: ReactNode
  fallback?: ReactNode
}

interface State {
  hasError: boolean
  error: Error | null
  errorInfo: ErrorInfo | null
}

export class ErrorBoundary extends Component<Props, State> {
  public state: State = {
    hasError: false,
    error: null,
    errorInfo: null,
  }

  public static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error, errorInfo: null }
  }

  public componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('ErrorBoundary caught:', error, errorInfo)
    this.setState({ errorInfo })
  }

  public render() {
    if (this.state.hasError) {
      if (this.props.fallback) {
        return this.props.fallback
      }
      
      return (
        <div className="p-4 bg-red-50 border border-red-200 rounded-lg">
          <h2 className="text-lg font-semibold text-red-800 mb-2">
            Something went wrong
          </h2>
          <details className="text-sm">
            <summary className="cursor-pointer text-red-600">
              Error Details (click to expand)
            </summary>
            <pre className="mt-2 p-3 bg-white rounded overflow-auto max-h-64">
              {this.state.error?.toString()}
              {'\n\n'}
              {this.state.errorInfo?.componentStack}
            </pre>
          </details>
          <Button
            className="mt-4"
            onClick={() => window.location.reload()}
          >
            Reload Page
          </Button>
        </div>
      )
    }

    return this.props.children
  }
}
```

### 5.4 Performance Monitor

```typescript
// components/debug/PerformanceMonitor.tsx
import { useEffect, useState } from 'react'

export function PerformanceMonitor() {
  const [metrics, setMetrics] = useState({
    fps: 0,
    memory: 0,
    renderCount: 0,
    lastRenderTime: 0,
  })
  
  useEffect(() => {
    let frameCount = 0
    let lastTime = performance.now()
    
    const measureFps = (currentTime: number) => {
      frameCount++
      
      if (currentTime - lastTime >= 1000) {
        setMetrics(prev => ({
          ...prev,
          fps: frameCount,
          memory: (performance as any).memory 
            ? (performance as any).memory.usedJSHeapSize / 1048576
            : 0,
        }))
        frameCount = 0
        lastTime = currentTime
      }
      
      requestAnimationFrame(measureFps)
    }
    
    const unsubscribe = requestAnimationFrame(measureFps)
    
    return () => cancelAnimationFrame(unsubscribe)
  }, [])
  
  return (
    <Card>
      <CardHeader>
        <CardTitle>Performance Monitor</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-4 gap-4">
          <StatCard
            label="FPS"
            value={metrics.fps}
            status={metrics.fps >= 55 ? 'good' : metrics.fps >= 30 ? 'warning' : 'bad'}
          />
          <StatCard
            label="Memory (MB)"
            value={metrics.memory.toFixed(1)}
            status={metrics.memory < 100 ? 'good' : metrics.memory < 200 ? 'warning' : 'bad'}
          />
          <StatCard label="Renders" value={metrics.renderCount} />
          <StatCard label="Last Render (ms)" value={metrics.lastRenderTime.toFixed(2)} />
        </div>
      </CardContent>
    </Card>
  )
}
```

---

## 6. API Client with Interceptors

```typescript
// lib/api.ts
import axios, { AxiosError, AxiosRequestConfig, AxiosResponse } from 'axios'
import { useToast } from '@/hooks/use-toast'

// Create axios instance with base configuration
const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8080',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor for logging
apiClient.interceptors.request.use(
  (config) => {
    console.log('[API Request]', {
      timestamp: new Date().toISOString(),
      method: config.method?.toUpperCase(),
      url: config.url,
      params: config.params,
      data: config.data,
      headers: config.headers,
    })
    
    // Add request to network inspector
    if (window.__AITK_NETWORK_INSPECTOR__) {
      window.__AITK_NETWORK_INSPECTOR__.addRequest({
        id: crypto.randomUUID(),
        timestamp: new Date().toISOString(),
        method: config.method?.toUpperCase() || 'GET',
        url: config.url || '',
        headers: config.headers,
        data: config.data,
      })
    }
    
    return config
  },
  (error) => {
    console.error('[API Request Error]', error)
    return Promise.reject(error)
  }
)

// Response interceptor for logging and error handling
apiClient.interceptors.response.use(
  (response) => {
    console.log('[API Response]', {
      timestamp: new Date().toISOString(),
      status: response.status,
      method: response.config.method?.toUpperCase(),
      url: response.config.url,
      duration: response.headers['x-response-time'],
      data: response.data,
    })
    
    // Update network inspector
    if (window.__AITK_NETWORK_INSPECTOR__) {
      window.__AITK_NETWORK_INSPECTOR__.updateResponse(response.config.id, {
        status: response.status,
        headers: response.headers,
        data: response.data,
        duration: response.headers['x-response-time'],
      })
    }
    
    return response
  },
  (error: AxiosError) => {
    console.error('[API Error]', {
      timestamp: new Date().toISOString(),
      url: error.config?.url,
      method: error.config?.method?.toUpperCase(),
      status: error.response?.status,
      data: error.response?.data,
      message: error.message,
    })
    
    // Show toast for errors
    const { showToast } = useToast.getState()
    showToast({
      title: 'API Error',
      description: error.message,
      variant: 'destructive',
    })
    
    return Promise.reject(error)
  }
)

// API methods
export const api = {
  // System
  getStatus: () => apiClient.get('/api/status'),
  getSystemState: () => apiClient.get('/api/state/system'),
  
  // Capture
  startCapture: () => apiClient.post('/api/start'),
  stopCapture: () => apiClient.post('/api/stop'),
  
  // Certificates
  checkCertificates: () => apiClient.get('/api/certificates/check'),
  installCertificates: () => apiClient.post('/api/certificates/install'),
  resetCertificates: () => apiClient.post('/api/certificates/reset'),
  uninstallCertificates: () => apiClient.post('/api/certificates/uninstall'),
  
  // Conversations
  getConversations: (params: any) => 
    apiClient.get('/api/conversations', { params }),
  getConversation: (id: string) => 
    apiClient.get(`/api/conversations/${id}`),
  searchConversations: (query: string) => 
    apiClient.get('/api/search', { params: { q: query } }),
  flagConversation: (id: string, flagged: boolean) =>
    apiClient.put(`/api/conversations/${id}/flag`, { flagged }),
  deleteConversation: (id: string) =>
    apiClient.delete(`/api/conversations/${id}`),
  
  // Analytics
  getAnalytics: (params: any) =>
    apiClient.get('/api/analytics', { params }),
  getTimeseries: (range: string, interval: string) =>
    apiClient.get('/api/analytics/timeseries', { params: { range, interval } }),
  
  // Settings
  getSettings: () => apiClient.get('/api/settings'),
  updateSettings: (settings: any) =>
    apiClient.put('/api/settings', settings),
  
  // Export
  exportConversations: (config: any) =>
    apiClient.post('/api/export', config),
  getExportHistory: () =>
    apiClient.get('/api/export/history'),
}

// Type for global network inspector
declare global {
  interface Window {
    __AITK_NETWORK_INSPECTOR__?: {
      addRequest: (request: any) => void
      updateResponse: (id: string, response: any) => void
    }
  }
}

export default apiClient
```

---

## 7. WebSocket Client

```typescript
// lib/websocket.ts
import { EventEmitter } from 'events'

class WebSocketClient extends EventEmitter {
  private ws: WebSocket | null = null
  private url: string
  private reconnectDelay: number = 1000
  private maxReconnectDelay: number = 30000
  private reconnectTimer: NodeJS.Timeout | null = null
  private isManualClose: boolean = false
  
  constructor(url: string) {
    super()
    this.url = url
  }
  
  connect() {
    this.isManualClose = false
    
    try {
      this.ws = new WebSocket(this.url)
      
      this.ws.onopen = () => {
        console.log('[WebSocket] Connected')
        this.emit('connected')
        this.reconnectDelay = 1000 // Reset delay on success
      }
      
      this.ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data)
          console.log('[WebSocket] Message:', message)
          this.emit(message.event, message.data)
          this.emit('message', message)
        } catch (error) {
          console.error('[WebSocket] Parse error:', error)
        }
      }
      
      this.ws.onclose = (event) => {
        console.log('[WebSocket] Disconnected', event.code, event.reason)
        this.emit('disconnected', { code: event.code, reason: event.reason })
        
        if (!this.isManualClose) {
          this.scheduleReconnect()
        }
      }
      
      this.ws.onerror = (error) => {
        console.error('[WebSocket] Error:', error)
        this.emit('error', error)
      }
    } catch (error) {
      console.error('[WebSocket] Connection error:', error)
      this.scheduleReconnect()
    }
  }
  
  private scheduleReconnect() {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer)
    }
    
    this.reconnectTimer = setTimeout(() => {
      console.log(`[WebSocket] Reconnecting in ${this.reconnectDelay}ms`)
      this.connect()
      
      // Exponential backoff
      this.reconnectDelay = Math.min(
        this.reconnectDelay * 2,
        this.maxReconnectDelay
      )
    }, this.reconnectDelay)
  }
  
  disconnect() {
    this.isManualClose = true
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer)
      this.reconnectTimer = null
    }
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
  }
  
  send(event: string, data: any) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      const message = JSON.stringify({ event, data })
      this.ws.send(message)
    } else {
      console.warn('[WebSocket] Cannot send, not connected')
    }
  }
}

// Singleton instance
export const websocket = new WebSocketClient(
  `ws://${import.meta.env.VITE_API_HOST || '127.0.0.1:8080'}/api/ws/state`
)

// Hook for React components
export function useWebSocket() {
  const [isConnected, setIsConnected] = useState(false)
  const [events, setEvents] = useState<any[]>([])
  
  useEffect(() => {
    const handleConnect = () => setIsConnected(true)
    const handleDisconnect = () => setIsConnected(false)
    const handleMessage = (message: any) => {
      setEvents(prev => [...prev.slice(-99), message]) // Keep last 100 events
    }
    
    websocket.on('connected', handleConnect)
    websocket.on('disconnected', handleDisconnect)
    websocket.on('message', handleMessage)
    
    websocket.connect()
    
    return () => {
      websocket.off('connected', handleConnect)
      websocket.off('disconnected', handleDisconnect)
      websocket.off('message', handleMessage)
    }
  }, [])
  
  return {
    isConnected,
    events,
    send: websocket.send.bind(websocket),
  }
}
```

---

## 8. Vite Configuration

```typescript
// vite.config.ts
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'path'

export default defineConfig({
  plugins: [
    react({
      // Enable React DevTools
      devTarget: 'es2022',
    }),
  ],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8080',
        changeOrigin: true,
      },
      '/api/ws': {
        target: 'ws://127.0.0.1:8080',
        ws: true,
      },
    },
  },
  build: {
    sourcemap: true, // Enable source maps for debugging
    rollupOptions: {
      output: {
        manualChunks: {
          'vendor-react': ['react', 'react-dom', 'react-router-dom'],
          'vendor-charts': ['recharts'],
          'vendor-table': ['@tanstack/react-table'],
          'vendor-ui': ['@radix-ui/*', 'class-variance-authority'],
        },
      },
    },
  },
  optimizeDeps: {
    include: ['react', 'react-dom', 'react-router-dom'],
  },
})
```

---

## 9. Package.json

```json
{
  "name": "aitk-webui",
  "version": "3.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview",
    "lint": "eslint src --ext ts,tsx",
    "lint:fix": "eslint src --ext ts,tsx --fix",
    "format": "prettier --write src/**/*.{ts,tsx}",
    "format:check": "prettier --check src/**/*.{ts,tsx}",
    "typecheck": "tsc --noEmit",
    "test": "vitest",
    "test:ui": "vitest --ui",
    "test:e2e": "playwright test",
    "analyze": "vite build --mode analyze"
  },
  "dependencies": {
    "@radix-ui/react-dialog": "^1.0.5",
    "@radix-ui/react-dropdown-menu": "^2.0.6",
    "@radix-ui/react-select": "^2.0.0",
    "@radix-ui/react-tabs": "^1.0.4",
    "@radix-ui/react-toast": "^1.1.5",
    "@radix-ui/react-tooltip": "^1.0.7",
    "@tanstack/react-query": "^5.17.0",
    "@tanstack/react-query-devtools": "^5.17.0",
    "@tanstack/react-table": "^8.11.0",
    "@tanstack/react-virtual": "^3.0.0",
    "axios": "^1.6.0",
    "class-variance-authority": "^0.7.0",
    "clsx": "^2.1.0",
    "lucide-react": "^0.300.0",
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-hook-form": "^7.49.0",
    "react-json-view": "^1.21.3",
    "react-router-dom": "^6.21.0",
    "recharts": "^2.10.0",
    "tailwind-merge": "^2.2.0",
    "tailwindcss-animate": "^1.0.7",
    "zod": "^3.22.0",
    "zustand": "^4.4.0"
  },
  "devDependencies": {
    "@playwright/test": "^1.40.0",
    "@testing-library/react": "^14.1.0",
    "@types/node": "^20.10.0",
    "@types/react": "^18.2.0",
    "@types/react-dom": "^18.2.0",
    "@typescript-eslint/eslint-plugin": "^6.15.0",
    "@typescript-eslint/parser": "^6.15.0",
    "@vitejs/plugin-react": "^4.2.0",
    "autoprefixer": "^10.4.16",
    "eslint": "^8.56.0",
    "eslint-plugin-react": "^7.33.0",
    "eslint-plugin-react-hooks": "^4.6.0",
    "postcss": "^8.4.32",
    "prettier": "^3.1.0",
    "prettier-plugin-tailwindcss": "^0.5.0",
    "rollup-plugin-visualizer": "^5.11.0",
    "tailwindcss": "^3.4.0",
    "typescript": "^5.3.0",
    "vite": "^5.0.0",
    "vitest": "^1.1.0"
  }
}
```

---

## 10. Development Workflow

### 10.1 Getting Started

```bash
# Install dependencies
cd webui
npm install

# Start dev server (with hot reload)
npm run dev

# Open browser to http://127.0.0.1:3000
# Backend API should be running on http://127.0.0.1:8080
```

### 10.2 Debugging Tools

**Install browser extensions:**
- React DevTools (Chrome/Firefox)
- Redux DevTools (Chrome/Firefox)

**Access debugging features:**
- React DevTools: Inspect component tree
- Redux DevTools: Time-travel state debugging
- Browser Network tab: See all API requests
- Console: View logged requests/responses

### 10.3 Building for Production

```bash
# Type check
npm run typecheck

# Lint
npm run lint

# Build
npm run build

# Preview production build
npm run preview
```

---

## 11. Summary

This frontend architecture provides:

✅ **Heavy debugging capabilities:**
- Redux DevTools for state inspection
- React DevTools for component debugging
- Network request/response logging
- Error boundaries with stack traces
- Performance monitoring

✅ **Heavy network visibility:**
- Real-time traffic feed
- Request/response inspection
- Signal breakdown visualization
- WebSocket event monitoring
- API interceptor logging

✅ **All app capabilities exposed:**
- Full CRUD for conversations
- Certificate management
- System configuration
- Analytics and insights
- Export functionality
- Tag management
- Diagnostics

✅ **Future-proof:**
- TypeScript for type safety
- Component-based architecture
- Modular design
- Easy to extend
- Industry-standard tools

**Next Step:** Implement this architecture in phases, starting with project scaffolding and core components.
