// src/hooks/useWebSocket.ts
import { useEffect, useRef, useCallback } from 'react'
import { useTaskStore } from '../store/businessStore'

const WS_BASE = import.meta.env.VITE_WS_URL || `ws://${window.location.host}/ws`

type WsMessage = {
  type: string
  payload?: any
}

export function useWebSocket(businessId: string | null) {
  const ws = useRef<WebSocket | null>(null)
  const reconnectTimer = useRef<number>()
  const updateTask = useTaskStore((s) => s.updateTask)
  const addTask = useTaskStore((s) => s.addTask)

  const connect = useCallback(() => {
    if (!businessId) return

    ws.current = new WebSocket(`${WS_BASE}/${businessId}`)

    ws.current.onopen = () => {
      console.log('[WS] Connected to business', businessId)
    }

    ws.current.onmessage = (e) => {
      try {
        const msg: WsMessage = JSON.parse(e.data)
        if (msg.type === 'ping') return

        if (msg.type === 'task.updated' && msg.payload?.id) {
          updateTask(msg.payload.id, msg.payload)
        }
        if (msg.type === 'task.created' && msg.payload) {
          addTask(msg.payload)
        }
      } catch {
        // ignore malformed
      }
    }

    ws.current.onclose = () => {
      // Reconnect after 3s
      reconnectTimer.current = window.setTimeout(connect, 3000)
    }

    ws.current.onerror = () => {
      ws.current?.close()
    }
  }, [businessId, updateTask, addTask])

  useEffect(() => {
    connect()
    return () => {
      clearTimeout(reconnectTimer.current)
      ws.current?.close()
    }
  }, [connect])
}
