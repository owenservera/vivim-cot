import { create } from 'zustand'
import { devtools } from 'zustand/middleware'
import { api } from '../lib/api'

interface CaptureState {
  isRunning: boolean
  pid: number | null
  uptime: number
  mode: 'proxy' | 'windivert'
  startTime: string | null
}

interface ProxyState {
  isListening: boolean
  port: number
  host: string
  activeConnections: number
  totalRequests: number
  rpm: number
  mitmdumpStatus: 'running' | 'hung' | 'crashed' | 'stopped'
  memoryMB: number
  cpuPercent: number
  lastError: string | null
}

interface ClassifierState {
  isLoaded: boolean
  providerCount: number
  lastRefresh: string | null
  modelsLoaded: string[]
  confidenceThreshold: number
  queueSize: number
}

interface CertificateState {
  isInstalled: boolean
  expiresAt: string | null
  hashMatch: boolean
  pemPath: string | null
  storeLocation: string | null
  daysUntilExpiry: number | null
}

interface DatabaseState {
  path: string
  sizeMB: number
  conversationCount: number
  isHealthy: boolean
  ftsWorking: boolean
}

interface SystemResources {
  cpuPercent: number
  memoryPercent: number
  diskUsageMB: number
}

interface TrafficEvent {
  id: string
  timestamp: string
  requestHost: string
  provider: string
  providerConfidence: number
  isAiTraffic: boolean
  confidence: number
  model: string | null
  requestSize: number
  responseSize: number
  durationMs: number
  error: string | null
}

interface SystemState {
  capture: CaptureState
  proxy: ProxyState
  classifier: ClassifierState
  certificate: CertificateState
  database: DatabaseState
  system: SystemResources
  trafficEvents: TrafficEvent[]
  isLoading: boolean
  error: string | null
  fetchSystemState: () => Promise<void>
  addTrafficEvent: (event: TrafficEvent) => void
  clearTrafficEvents: () => void
}

export const useSystemStore = create<SystemState>()(
  devtools(
    (set, get) => ({
      capture: {
        isRunning: false,
        pid: null,
        uptime: 0,
        mode: 'proxy',
        startTime: null,
      },
      proxy: {
        isListening: false,
        port: 9876,
        host: '127.0.0.1',
        activeConnections: 0,
        totalRequests: 0,
        rpm: 0,
        mitmdumpStatus: 'stopped',
        memoryMB: 0,
        cpuPercent: 0,
        lastError: null,
      },
      classifier: {
        isLoaded: false,
        providerCount: 0,
        lastRefresh: null,
        modelsLoaded: [],
        confidenceThreshold: 0.5,
        queueSize: 0,
      },
      certificate: {
        isInstalled: false,
        expiresAt: null,
        hashMatch: false,
        pemPath: null,
        storeLocation: null,
        daysUntilExpiry: null,
      },
      database: {
        path: '',
        sizeMB: 0,
        conversationCount: 0,
        isHealthy: true,
        ftsWorking: true,
      },
      system: {
        cpuPercent: 0,
        memoryPercent: 0,
        diskUsageMB: 0,
      },
      trafficEvents: [],
      isLoading: false,
      error: null,

      fetchSystemState: async () => {
        set({ isLoading: true, error: null })
        try {
          const response = await api.getSystemState()
          const data = response.data
          set({
            capture: data.capture,
            proxy: data.proxy,
            classifier: data.classifier,
            certificate: data.certificate,
            database: data.database,
            system: data.system,
            isLoading: false,
          })
        } catch (error) {
          const message = error instanceof Error ? error.message : 'Failed to fetch system state'
          set({ error: message, isLoading: false })
          console.error('Failed to fetch system state:', error)
        }
      },

      addTrafficEvent: (event: TrafficEvent) => {
        set((state) => ({
          trafficEvents: [event, ...state.trafficEvents].slice(0, 100),
        }))
      },

      clearTrafficEvents: () => {
        set({ trafficEvents: [] })
      },
    }),
    { name: 'aitk-system' }
  )
)
