// src/components/ui/index.tsx
import clsx from 'clsx'

// ── Status Badge ──────────────────────────────────────────────────────────────
const STATUS_MAP: Record<string, string> = {
  running:    'badge-running',
  completed:  'badge-completed',
  failed:     'badge-failed',
  pending:    'badge-pending',
  queued:     'badge-pending',
  cancelled:  'badge-idle',
  idle:       'badge-idle',
  paused:     'badge-idle',
  online:     'badge-completed',
  offline:    'badge-failed',
  active:     'badge-completed',
  archived:   'badge-idle',
}

export function StatusBadge({ status }: { status: string }) {
  return (
    <span className={clsx(
      'inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full text-[10px] font-mono uppercase tracking-wider',
      STATUS_MAP[status] || 'badge-idle'
    )}>
      <span className="w-1 h-1 rounded-full bg-current" />
      {status}
    </span>
  )
}

// ── Priority Badge ────────────────────────────────────────────────────────────
const PRIORITY_MAP: Record<string, string> = {
  critical: 'text-ember-400 border-ember-500/30 bg-ember-500/5',
  high:     'text-volt-400 border-volt-500/30 bg-volt-400/5',
  normal:   'text-slate-400 border-obsidian-600 bg-obsidian-800/50',
  low:      'text-slate-600 border-obsidian-700 bg-transparent',
}

export function PriorityBadge({ priority }: { priority: string }) {
  return (
    <span className={clsx(
      'inline-flex px-2 py-0.5 rounded text-[10px] font-mono uppercase tracking-wider border',
      PRIORITY_MAP[priority] || PRIORITY_MAP.normal
    )}>
      {priority}
    </span>
  )
}

// ── Metric Card ───────────────────────────────────────────────────────────────
export function MetricCard({
  label, value, sub, accent = false
}: {
  label: string; value: string | number; sub?: string; accent?: boolean
}) {
  return (
    <div className="panel p-5 flex flex-col gap-1 animate-slide-up">
      <p className="metric-label">{label}</p>
      <p className={clsx('metric-value', accent && 'text-volt-400')}>{value}</p>
      {sub && <p className="text-xs text-slate-600 font-mono">{sub}</p>}
    </div>
  )
}

// ── Progress Bar ──────────────────────────────────────────────────────────────
export function ProgressBar({
  value, max, color = 'volt'
}: {
  value: number; max: number; color?: 'volt' | 'ice' | 'ember' | 'jade'
}) {
  const pct = max > 0 ? Math.min((value / max) * 100, 100) : 0
  const colorMap = {
    volt: 'bg-volt-400',
    ice: 'bg-ice-400',
    ember: 'bg-ember-400',
    jade: 'bg-jade-400',
  }
  return (
    <div className="h-1.5 bg-obsidian-800 rounded-full overflow-hidden">
      <div
        className={clsx('h-full rounded-full transition-all duration-700', colorMap[color])}
        style={{ width: `${pct}%` }}
      />
    </div>
  )
}

// ── Empty State ───────────────────────────────────────────────────────────────
export function EmptyState({ icon: Icon, title, subtitle, action }: {
  icon: any; title: string; subtitle?: string; action?: React.ReactNode
}) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-center">
      <div className="w-12 h-12 rounded-xl bg-obsidian-800 border border-obsidian-700 flex items-center justify-center mb-4">
        <Icon size={20} className="text-slate-600" />
      </div>
      <p className="text-sm text-slate-400 font-medium">{title}</p>
      {subtitle && <p className="text-xs text-slate-600 mt-1">{subtitle}</p>}
      {action && <div className="mt-4">{action}</div>}
    </div>
  )
}

// ── Modal wrapper ─────────────────────────────────────────────────────────────
export function Modal({ open, onClose, title, children }: {
  open: boolean; onClose: () => void; title: string; children: React.ReactNode
}) {
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-obsidian-950/80 backdrop-blur-sm" onClick={onClose} />
      <div className="relative panel w-full max-w-lg animate-slide-up shadow-2xl">
        <div className="flex items-center justify-between px-6 py-4 border-b border-obsidian-700">
          <h2 className="font-display text-sm font-bold text-white">{title}</h2>
          <button onClick={onClose} className="text-slate-600 hover:text-white transition-colors text-lg leading-none">×</button>
        </div>
        <div className="px-6 py-5">{children}</div>
      </div>
    </div>
  )
}

// ── Input ─────────────────────────────────────────────────────────────────────
export function Input({ label, ...props }: React.InputHTMLAttributes<HTMLInputElement> & { label?: string }) {
  return (
    <div className="flex flex-col gap-1.5">
      {label && <label className="text-xs text-slate-500 font-mono uppercase tracking-wider">{label}</label>}
      <input
        {...props}
        className={clsx(
          'bg-obsidian-800 border border-obsidian-700 text-white text-sm rounded-lg px-3 py-2.5 font-sans',
          'placeholder:text-slate-600 focus:outline-none focus:border-volt-400/50 transition-colors',
          props.className
        )}
      />
    </div>
  )
}

export function Select({ label, children, ...props }: React.SelectHTMLAttributes<HTMLSelectElement> & { label?: string }) {
  return (
    <div className="flex flex-col gap-1.5">
      {label && <label className="text-xs text-slate-500 font-mono uppercase tracking-wider">{label}</label>}
      <select
        {...props}
        className={clsx(
          'bg-obsidian-800 border border-obsidian-700 text-white text-sm rounded-lg px-3 py-2.5',
          'focus:outline-none focus:border-volt-400/50 transition-colors cursor-pointer',
          props.className
        )}
      >
        {children}
      </select>
    </div>
  )
}

export function Textarea({ label, ...props }: React.TextareaHTMLAttributes<HTMLTextAreaElement> & { label?: string }) {
  return (
    <div className="flex flex-col gap-1.5">
      {label && <label className="text-xs text-slate-500 font-mono uppercase tracking-wider">{label}</label>}
      <textarea
        {...props}
        className={clsx(
          'bg-obsidian-800 border border-obsidian-700 text-white text-sm rounded-lg px-3 py-2.5 font-sans resize-none',
          'placeholder:text-slate-600 focus:outline-none focus:border-volt-400/50 transition-colors',
          props.className
        )}
      />
    </div>
  )
}
