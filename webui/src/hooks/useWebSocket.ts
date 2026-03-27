import { useEffect, useState, useCallback, useRef } from 'react'
import { useSystemStore } from '../stores/systemStore'

interface WebSocketMessage {
  event: string
  data: unknown
}

export function useWebSocket() {
  const [isConnected, setIsConnected] = useState(false)
  const [lastMessage, setLastMessage] = useState<WebSocketMessage | null>(null)
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null)
  const reconnectAttempts = useRef(0)
  const addTrafficEvent = useSystemStore((state) => state.addTrafficEvent)

  const connect = useCallback(() => {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${protocol}//${window.location.host}/ws/events`

    try {
      wsRef.current = new WebSocket(wsUrl)

      wsRef.current.onopen = () => {
        console.log('[WebSocket] Connected')
        setIsConnected(true)
        reconnectAttempts.current = 0
      }

      wsRef.current.onmessage = (event) => {
        try {
          const message: WebSocketMessage = JSON.parse(event.data)
          setLastMessage(message)

          if (message.event === 'traffic.captured') {
            const data = message.data as {
              id: string
              timestamp: string
              request_host: string
              provider: string
              provider_confidence: number
              is_ai_traffic: boolean
              confidence: number
              model: string | null
              request_size: number
              response_size: number
              duration_ms: number
              error: string | null
            }
            addTrafficEvent({
              id: data.id,
              timestamp: data.timestamp,
              requestHost: data.request_host,
              provider: data.provider,
              providerConfidence: data.provider_confidence,
              isAiTraffic: data.is_ai_traffic,
              confidence: data.confidence,
              model: data.model,
              requestSize: data.request_size,
              responseSize: data.response_size,
              durationMs: data.duration_ms,
              error: data.error,
            })
          }

          console.log('[WebSocket] Message:', message.event, message.data)
        } catch (error) {
          console.error('[WebSocket] Parse error:', error)
        }
      }

      wsRef.current.onclose = (event) => {
        console.log('[WebSocket] Disconnected', event.code, event.reason)
        setIsConnected(false)
        scheduleReconnect()
      }

      wsRef.current.onerror = (error) => {
        console.error('[WebSocket] Error:', error)
      }
    } catch (error) {
      console.error('[WebSocket] Connection error:', error)
      scheduleReconnect()
    }
  }, [addTrafficEvent])

  const scheduleReconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current)
    }

    const delay = Math.min(1000 * Math.pow(2, reconnectAttempts.current), 30000)
    reconnectAttempts.current++

    console.log(`[WebSocket] Reconnecting in ${delay}ms (attempt ${reconnectAttempts.current})`)

    reconnectTimeoutRef.current = setTimeout(() => {
      connect()
    }, delay)
  }, [connect])

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current)
    }
    if (wsRef.current) {
      wsRef.current.close()
      wsRef.current = null
    }
  }, [])

  useEffect(() => {
    connect()
    return () => {
      disconnect()
    }
  }, [connect, disconnect, addTrafficEvent])

  return {
    isConnected,
    lastMessage,
    connect,
    disconnect,
  }
}
