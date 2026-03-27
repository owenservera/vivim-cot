import { Activity, Shield, Database, Wifi, WifiOff } from 'lucide-react'
import { useSystemStore } from '../stores/systemStore'

interface StatusBarProps {
  isWsConnected: boolean
}

export default function StatusBar({ isWsConnected }: StatusBarProps) {
  const { capture, proxy, certificate, database, isLoading } = useSystemStore()

  const getCaptureStatus = () => {
    if (isLoading) return { color: 'bg-yellow-500', text: 'Loading...' }
    if (capture.isRunning) return { color: 'bg-green-500', text: 'Capturing' }
    return { color: 'bg-red-500', text: 'Stopped' }
  }

  const getProxyStatus = () => {
    if (!capture.isRunning) return { color: 'bg-gray-500', text: 'N/A' }
    if (proxy.isListening) return { color: 'bg-green-500', text: `Listening :${proxy.port}` }
    if (proxy.mitmdumpStatus === 'hung') return { color: 'bg-orange-500', text: 'Hung' }
    if (proxy.mitmdumpStatus === 'crashed') return { color: 'bg-red-500', text: 'Crashed' }
    return { color: 'bg-yellow-500', text: 'Starting...' }
  }

  const getCertStatus = () => {
    if (certificate.isInstalled) {
      return { color: 'bg-green-500', text: 'Cert OK' }
    }
    return { color: 'bg-yellow-500', text: 'Cert Needed' }
  }

  const getDbStatus = () => {
    if (!database.isHealthy) return { color: 'bg-red-500', text: 'DB Error' }
    return { color: 'bg-green-500', text: `DB: ${database.conversationCount}` }
  }

  const captureStatus = getCaptureStatus()
  const proxyStatus = getProxyStatus()
  const certStatus = getCertStatus()
  const dbStatus = getDbStatus()

  return (
    <header className="bg-card border-b border-border sticky top-0 z-50">
      <div className="flex items-center justify-between px-6 py-3">
        <div className="flex items-center gap-3">
          <h1 className="text-xl font-bold text-primary">[AITK] Control Panel</h1>
        </div>

        <div className="flex items-center gap-4">
          <StatusIndicator
            icon={<Activity className="w-4 h-4" />}
            color={captureStatus.color}
            label={captureStatus.text}
            title="Capture Status"
          />
          <StatusIndicator
            icon={<Shield className="w-4 h-4" />}
            color={certStatus.color}
            label={certStatus.text}
            title="Certificate Status"
          />
          <StatusIndicator
            icon={<Database className="w-4 h-4" />}
            color={dbStatus.color}
            label={dbStatus.text}
            title="Database Status"
          />
          <StatusIndicator
            icon={isWsConnected ? <Wifi className="w-4 h-4" /> : <WifiOff className="w-4 h-4" />}
            color={isWsConnected ? 'bg-green-500' : 'bg-red-500'}
            label={isWsConnected ? 'Live' : 'Offline'}
            title="WebSocket Connection"
          />
        </div>
      </div>
    </header>
  )
}

interface StatusIndicatorProps {
  icon: React.ReactNode
  color: string
  label: string
  title: string
}

function StatusIndicator({ icon, color, label, title }: StatusIndicatorProps) {
  return (
    <div className="flex items-center gap-2 px-3 py-1.5 rounded-full bg-muted" title={title}>
      <div className={`w-2 h-2 rounded-full ${color}`} />
      {icon}
      <span className="text-sm font-medium">{label}</span>
    </div>
  )
}
