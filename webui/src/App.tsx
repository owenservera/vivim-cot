import { useState, useEffect } from 'react'
import { useSystemStore } from './stores/systemStore'
import { useWebSocket } from './hooks/useWebSocket'
import StatusBar from './components/StatusBar'
import Dashboard from './pages/Dashboard'
import Sidebar from './components/Sidebar'

function App() {
  const [currentPage, setCurrentPage] = useState('dashboard')
  const { fetchSystemState } = useSystemStore()
  const { isConnected } = useWebSocket()

  useEffect(() => {
    fetchSystemState()
    const interval = setInterval(fetchSystemState, 5000)
    return () => clearInterval(interval)
  }, [fetchSystemState])

  return (
    <div className="min-h-screen bg-background">
      <StatusBar isWsConnected={isConnected} />
      <div className="flex">
        <Sidebar currentPage={currentPage} onNavigate={setCurrentPage} />
        <main className="flex-1 p-6 ml-64">
          {currentPage === 'dashboard' && <Dashboard />}
          {currentPage === 'conversations' && <div className="text-foreground">Conversations - Coming Soon</div>}
          {currentPage === 'providers' && <div className="text-foreground">Providers - Coming Soon</div>}
          {currentPage === 'diagnostics' && <div className="text-foreground">Diagnostics - Coming Soon</div>}
          {currentPage === 'settings' && <div className="text-foreground">Settings - Coming Soon</div>}
        </main>
      </div>
    </div>
  )
}

export default App
