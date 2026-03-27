import { Play, Square, RefreshCw, AlertCircle, CheckCircle, XCircle, Clock } from 'lucide-react'
import { useSystemStore } from '../stores/systemStore'
import { api } from '../lib/api'

export default function Dashboard() {
  const {
    capture,
    proxy,
    classifier,
    certificate,
    database,
    system,
    trafficEvents,
    isLoading,
    error,
    fetchSystemState,
    clearTrafficEvents,
  } = useSystemStore()

  const handleStartCapture = async () => {
    try {
      await api.startCapture()
      await fetchSystemState()
    } catch (err) {
      console.error('Failed to start capture:', err)
    }
  }

  const handleStopCapture = async () => {
    try {
      await api.stopCapture()
      await fetchSystemState()
    } catch (err) {
      console.error('Failed to stop capture:', err)
    }
  }

  const formatUptime = (seconds: number) => {
    const hours = Math.floor(seconds / 3600)
    const minutes = Math.floor((seconds % 3600) / 60)
    if (hours > 0) return `${hours}h ${minutes}m`
    return `${minutes}m`
  }

  return (
    <div className="space-y-6">
      {error && (
        <div className="flex items-center gap-2 p-4 bg-destructive/10 border border-destructive rounded-lg text-destructive">
          <AlertCircle className="w-5 h-5" />
          <span>{error}</span>
          <button onClick={fetchSystemState} className="ml-auto underline">
            Retry
          </button>
        </div>
      )}

      <div className="flex gap-4">
        <button
          onClick={handleStartCapture}
          disabled={capture.isRunning || isLoading}
          className="flex items-center gap-2 px-6 py-3 bg-green-600 hover:bg-green-700 disabled:bg-gray-600 rounded-lg font-medium"
        >
          <Play className="w-5 h-5" />
          Start Capture
        </button>
        <button
          onClick={handleStopCapture}
          disabled={!capture.isRunning || isLoading}
          className="flex items-center gap-2 px-6 py-3 bg-red-600 hover:bg-red-700 disabled:bg-gray-600 rounded-lg font-medium"
        >
          <Square className="w-5 h-5" />
          Stop Capture
        </button>
        <button
          onClick={fetchSystemState}
          disabled={isLoading}
          className="flex items-center gap-2 px-6 py-3 bg-blue-600 hover:bg-blue-700 rounded-lg font-medium"
        >
          <RefreshCw className={`w-5 h-5 ${isLoading ? 'animate-spin' : ''}`} />
          Refresh
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Capture"
          value={capture.isRunning ? 'Running' : 'Stopped'}
          subtitle={capture.isRunning ? `PID: ${capture.pid} | ${formatUptime(capture.uptime)}` : ''}
          icon={capture.isRunning ? <CheckCircle className="w-6 h-6 text-green-500" /> : <XCircle className="w-6 h-6 text-red-500" />}
        />
        <StatCard
          title="Proxy"
          value={proxy.isListening ? `:${proxy.port}` : 'Not listening'}
          subtitle={`${proxy.activeConnections} active | ${proxy.totalRequests} total | ${proxy.rpm.toFixed(1)}/min`}
          icon={proxy.isListening ? <CheckCircle className="w-6 h-6 text-green-500" /> : <XCircle className="w-6 h-6 text-red-500" />}
        />
        <StatCard
          title="Classifier"
          value={`${classifier.providerCount} providers`}
          subtitle={classifier.isLoaded ? `${classifier.modelsLoaded.length} models loaded` : 'Not loaded'}
          icon={classifier.isLoaded ? <CheckCircle className="w-6 h-6 text-green-500" /> : <XCircle className="w-6 h-6 text-yellow-500" />}
        />
        <StatCard
          title="Database"
          value={`${database.conversationCount} conversations`}
          subtitle={`${database.sizeMB.toFixed(1)} MB | ${database.isHealthy ? 'Healthy' : 'Error'}`}
          icon={database.isHealthy ? <CheckCircle className="w-6 h-6 text-green-500" /> : <XCircle className="w-6 h-6 text-red-500" />}
        />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <ComponentStatus
          title="Proxy Status"
          status={proxy.mitmdumpStatus}
          details={[
            { label: 'Listening', value: proxy.isListening ? 'Yes' : 'No' },
            { label: 'Connections', value: proxy.activeConnections.toString() },
            { label: 'Memory', value: `${proxy.memoryMB.toFixed(1)} MB` },
            { label: 'CPU', value: `${proxy.cpuPercent.toFixed(1)}%` },
            { label: 'Last Error', value: proxy.lastError || 'None' },
          ]}
        />
        <ComponentStatus
          title="Certificate"
          status={certificate.isInstalled ? 'ok' : 'missing'}
          details={[
            { label: 'Installed', value: certificate.isInstalled ? 'Yes' : 'No' },
            { label: 'Hash Match', value: certificate.hashMatch ? 'Yes' : 'No' },
            { label: 'Expires', value: certificate.daysUntilExpiry ? `in ${certificate.daysUntilExpiry} days` : 'N/A' },
            { label: 'Store', value: certificate.storeLocation || 'N/A' },
          ]}
        />
        <ComponentStatus
          title="System Resources"
          status="ok"
          details={[
            { label: 'CPU', value: `${system.cpuPercent.toFixed(1)}%` },
            { label: 'Memory', value: `${system.memoryPercent.toFixed(1)}%` },
            { label: 'Disk', value: `${system.diskUsageMB} MB` },
          ]}
        />
      </div>

      <div className="bg-card border border-border rounded-lg">
        <div className="flex items-center justify-between p-4 border-b border-border">
          <h2 className="text-lg font-semibold">Live Traffic Feed</h2>
          <button
            onClick={clearTrafficEvents}
            className="px-3 py-1 text-sm bg-muted hover:bg-muted/80 rounded"
          >
            Clear
          </button>
        </div>
        <div className="max-h-96 overflow-y-auto">
          {trafficEvents.length === 0 ? (
            <div className="p-8 text-center text-muted-foreground">
              <Clock className="w-8 h-8 mx-auto mb-2 opacity-50" />
              <p>No traffic captured yet</p>
              <p className="text-sm">Start capture and make AI API requests to see activity</p>
            </div>
          ) : (
            <table className="w-full">
              <thead className="bg-muted sticky top-0">
                <tr>
                  <th className="text-left p-3 text-sm font-medium">Time</th>
                  <th className="text-left p-3 text-sm font-medium">Host</th>
                  <th className="text-left p-3 text-sm font-medium">Provider</th>
                  <th className="text-left p-3 text-sm font-medium">Confidence</th>
                  <th className="text-left p-3 text-sm font-medium">Size</th>
                  <th className="text-left p-3 text-sm font-medium">Status</th>
                </tr>
              </thead>
              <tbody>
                {trafficEvents.map((event) => (
                  <tr key={event.id} className="border-t border-border hover:bg-muted/50">
                    <td className="p-3 text-sm">{new Date(event.timestamp).toLocaleTimeString()}</td>
                    <td className="p-3 text-sm font-mono">{event.requestHost}</td>
                    <td className="p-3 text-sm">
                      <span className="px-2 py-1 bg-primary/20 text-primary rounded text-xs">
                        {event.provider}
                      </span>
                    </td>
                    <td className="p-3 text-sm">
                      <span
                        className={`px-2 py-1 rounded text-xs ${
                          event.confidence > 0.8
                            ? 'bg-green-500/20 text-green-500'
                            : event.confidence > 0.5
                            ? 'bg-yellow-500/20 text-yellow-500'
                            : 'bg-red-500/20 text-red-500'
                        }`}
                      >
                        {(event.confidence * 100).toFixed(0)}%
                      </span>
                    </td>
                    <td className="p-3 text-sm">
                      {(event.requestSize / 1024).toFixed(1)}KB / {(event.responseSize / 1024).toFixed(1)}KB
                    </td>
                    <td className="p-3 text-sm">
                      {event.error ? (
                        <span className="text-red-500">{event.error}</span>
                      ) : event.isAiTraffic ? (
                        <span className="text-green-500">Captured</span>
                      ) : (
                        <span className="text-gray-500">Ignored</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  )
}

interface StatCardProps {
  title: string
  value: string
  subtitle: string
  icon: React.ReactNode
}

function StatCard({ title, value, subtitle, icon }: StatCardProps) {
  return (
    <div className="bg-card border border-border rounded-lg p-4">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-muted-foreground">{title}</p>
          <p className="text-2xl font-bold mt-1">{value}</p>
          <p className="text-xs text-muted-foreground mt-1">{subtitle}</p>
        </div>
        {icon}
      </div>
    </div>
  )
}

interface ComponentStatusProps {
  title: string
  status: string
  details: { label: string; value: string }[]
}

function ComponentStatus({ title, status, details }: ComponentStatusProps) {
  const statusColor =
    status === 'ok' || status === 'running'
      ? 'bg-green-500'
      : status === 'missing' || status === 'stopped'
      ? 'bg-gray-500'
      : 'bg-yellow-500'

  return (
    <div className="bg-card border border-border rounded-lg p-4">
      <div className="flex items-center gap-2 mb-3">
        <div className={`w-2 h-2 rounded-full ${statusColor}`} />
        <h3 className="font-semibold">{title}</h3>
      </div>
      <div className="space-y-2">
        {details.map((detail) => (
          <div key={detail.label} className="flex justify-between text-sm">
            <span className="text-muted-foreground">{detail.label}</span>
            <span className="font-mono">{detail.value}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
