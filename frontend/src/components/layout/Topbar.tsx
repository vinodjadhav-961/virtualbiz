// src/components/layout/Topbar.tsx
import { useState, useEffect } from 'react'
import { useLocation } from 'react-router-dom'
import { Signal, AlertCircle } from 'lucide-react'
import { useBusinessStore } from '../../store/businessStore'
import clsx from 'clsx'

const PAGE_TITLES: Record<string, string> = {
  '/':         'Business Overview',
  '/agents':   'Agents',
  '/tasks':    'Tasks',
  '/tools':    'Tool Integrations',
  '/budget':   'Budget Control',
  '/logs':     'Audit Logs',
  '/nodes':    'Execution Nodes',
  '/business': 'Business Settings',
}

export function Topbar() {
  const { pathname } = useLocation()
  const title = PAGE_TITLES[pathname] || 'VirtualBiz'
  const active = useBusinessStore((s) => s.active)
  const [wsStatus, setWsStatus] = useState<'live' | 'reconnecting'>('live')

  return (
    <header className="h-14 shrink-0 flex items-center justify-between px-6 border-b border-obsidian-700 bg-obsidian-900/50 backdrop-blur-sm">
      <div>
        <h1 className="font-display text-sm font-bold text-white tracking-tight">{title}</h1>
        {active && (
          <p className="text-[10px] text-slate-600 font-mono">{active.name} · {active.status.toUpperCase()}</p>
        )}
      </div>

      <div className="flex items-center gap-4">
        {/* Live indicator */}
        <div className={clsx(
          'flex items-center gap-1.5 text-xs font-mono px-2.5 py-1 rounded-full border',
          wsStatus === 'live'
            ? 'border-jade-500/20 text-jade-400 bg-jade-500/5'
            : 'border-ember-500/20 text-ember-400 bg-ember-500/5'
        )}>
          <span className={clsx(
            'w-1.5 h-1.5 rounded-full',
            wsStatus === 'live' ? 'bg-jade-400 animate-pulse-volt' : 'bg-ember-400'
          )} />
          {wsStatus === 'live' ? 'LIVE' : 'RECONNECTING'}
        </div>

        {/* Current time */}
        <LiveClock />
      </div>
    </header>
  )
}

function LiveClock() {
  const [time, setTime] = useState(new Date())
  useEffect(() => {
    const id = setInterval(() => setTime(new Date()), 1000)
    return () => clearInterval(id)
  }, [])
  return (
    <span className="font-mono text-xs text-slate-600">
      {time.toUTCString().slice(17, 25)} UTC
    </span>
  )
}
