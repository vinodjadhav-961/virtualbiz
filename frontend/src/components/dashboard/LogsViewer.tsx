// src/components/dashboard/LogsViewer.tsx
import { useState, useEffect, useRef } from 'react'
import { Terminal, RefreshCw } from 'lucide-react'
import { logsApi } from '../../api/client'
import { useBusinessStore } from '../../store/businessStore'
import { formatDistanceToNow } from 'date-fns'

const ACTION_COLOR: Record<string, string> = {
  'task.created':     'text-ice-400',
  'task.approved':    'text-volt-400',
  'task.completed':   'text-jade-400',
  'agent.created':    'text-ice-400',
  'agent.emergency_stop': 'text-ember-400',
  'tool.connected':   'text-volt-400',
  'business.created': 'text-jade-400',
  'node.registered':  'text-ice-400',
}

export function LogsViewer() {
  const active = useBusinessStore((s) => s.active)
  const [logs, setLogs] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef<HTMLDivElement>(null)

  const fetch = async () => {
    if (!active) return
    setLoading(true)
    try {
      const { data } = await logsApi.list(active.id, { page_size: 30 })
      setLogs(data)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetch() }, [active?.id])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [logs])

  return (
    <div className="panel animate-slide-up" style={{ animationDelay: '250ms' }}>
      <div className="px-5 py-3 border-b border-obsidian-700 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Terminal size={13} className="text-jade-400" />
          <h3 className="font-display text-xs font-bold text-white">Audit Log</h3>
        </div>
        <button
          onClick={fetch}
          className="text-slate-600 hover:text-slate-400 transition-colors"
        >
          <RefreshCw size={12} className={loading ? 'animate-spin' : ''} />
        </button>
      </div>

      <div className="h-48 overflow-y-auto px-3 py-2 space-y-1 font-mono text-[11px]">
        {logs.length === 0 && (
          <p className="text-slate-700 py-4 text-center">AWAITING EVENTS...</p>
        )}
        {logs.map((log) => (
          <div key={log.id} className="flex items-start gap-2 hover:bg-obsidian-800/30 px-1 py-0.5 rounded">
            <span className="text-slate-700 shrink-0 tabular-nums">
              {new Date(log.created_at).toLocaleTimeString()}
            </span>
            <span className={ACTION_COLOR[log.action] || 'text-slate-500'}>
              {log.action}
            </span>
            {log.resource && (
              <span className="text-slate-700">
                {log.resource}:{log.resource_id?.slice(0, 8)}
              </span>
            )}
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
    </div>
  )
}
