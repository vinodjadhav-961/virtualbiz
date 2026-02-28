// src/components/dashboard/BusinessOverview.tsx
import { TrendingUp, Target, Zap } from 'lucide-react'
import { ProgressBar } from '../ui'
import { useBusinessStore } from '../../store/businessStore'

export function BusinessOverview() {
  const active = useBusinessStore((s) => s.active)
  if (!active) return null

  const revenue = 28400   // would come from analytics API
  const goal = active.monthly_revenue_goal || 50000
  const pct = Math.round((revenue / goal) * 100)

  return (
    <div className="panel p-6 animate-slide-up">
      <div className="flex items-start justify-between mb-6">
        <div>
          <h2 className="font-display font-bold text-white text-lg">{active.name}</h2>
          <p className="text-xs text-slate-500 mt-0.5 max-w-xs">{active.mission || 'No mission defined'}</p>
        </div>
        <span className="text-[10px] font-mono text-slate-600 border border-obsidian-700 px-2 py-1 rounded">
          {active.industry || 'UNSET'}
        </span>
      </div>

      {/* Revenue progress */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Target size={13} className="text-volt-400" />
            <span className="text-xs text-slate-400 font-sans">Monthly Revenue Goal</span>
          </div>
          <div className="flex items-baseline gap-1">
            <span className="font-display font-bold text-white text-lg">${revenue.toLocaleString()}</span>
            <span className="text-xs text-slate-600">/ ${goal.toLocaleString()}</span>
          </div>
        </div>
        <ProgressBar value={revenue} max={goal} color="volt" />
        <div className="flex items-center gap-1.5">
          <TrendingUp size={11} className="text-jade-400" />
          <span className="text-[11px] text-jade-400 font-mono">{pct}% of goal reached this month</span>
        </div>
      </div>
    </div>
  )
}

// ─────────────────────────────────────────────────────────────────────────────
// src/components/dashboard/TaskStatusBoard.tsx
import { useTaskStore } from '../../store/businessStore'
import { StatusBadge, PriorityBadge } from '../ui'
import { formatDistanceToNow } from 'date-fns'

export function TaskStatusBoard() {
  const tasks = useTaskStore((s) => s.tasks)
  const recent = tasks.slice(0, 6)

  const statusCounts = tasks.reduce((acc, t) => {
    acc[t.status] = (acc[t.status] || 0) + 1
    return acc
  }, {} as Record<string, number>)

  return (
    <div className="panel animate-slide-up" style={{ animationDelay: '100ms' }}>
      <div className="px-5 py-4 border-b border-obsidian-700 flex items-center justify-between">
        <h3 className="font-display text-sm font-bold text-white">Task Pipeline</h3>
        <div className="flex items-center gap-3">
          {['running', 'pending', 'completed'].map((s) => (
            <div key={s} className="flex items-center gap-1.5">
              <span className="text-[10px] font-mono text-slate-600 uppercase">{s}</span>
              <span className="text-[10px] font-mono text-white">{statusCounts[s] || 0}</span>
            </div>
          ))}
        </div>
      </div>
      <div className="divide-y divide-obsidian-800">
        {recent.length === 0 && (
          <p className="px-5 py-8 text-center text-xs text-slate-600 font-mono">NO TASKS YET</p>
        )}
        {recent.map((task) => (
          <div key={task.id} className="px-5 py-3 flex items-center gap-3 hover:bg-obsidian-800/50 transition-colors">
            <StatusBadge status={task.status} />
            <span className="flex-1 text-sm text-white font-sans truncate">{task.title}</span>
            <PriorityBadge priority={task.priority} />
            <span className="text-[10px] text-slate-600 font-mono shrink-0">
              {formatDistanceToNow(new Date(task.created_at), { addSuffix: true })}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}
