// src/pages/Tasks.tsx
import { useState, useEffect } from 'react'
import { ListTodo, Plus, Check, X, ChevronDown, Loader2 } from 'lucide-react'
import { taskApi } from '../api/client'
import { useBusinessStore, useTaskStore } from '../store/businessStore'
import { StatusBadge, PriorityBadge, EmptyState, Modal, Input, Select, Textarea } from '../components/ui'
import { formatDistanceToNow } from 'date-fns'

const STATUS_FILTERS = ['all', 'pending', 'queued', 'running', 'completed', 'failed']

export function Tasks() {
  const active = useBusinessStore((s) => s.active)
  const { tasks, fetchTasks, loading } = useTaskStore()
  const [filter, setFilter] = useState('all')
  const [showCreate, setShowCreate] = useState(false)
  const [expanded, setExpanded] = useState<string | null>(null)

  useEffect(() => { if (active) fetchTasks(active.id) }, [active?.id])

  const filtered = filter === 'all' ? tasks : tasks.filter((t) => t.status === filter)

  const handleApprove = async (taskId: string) => {
    if (!active) return
    await taskApi.approve(taskId, active.id)
    fetchTasks(active.id)
  }

  const handleCancel = async (taskId: string) => {
    if (!active) return
    await taskApi.cancel(taskId, active.id)
    fetchTasks(active.id)
  }

  return (
    <div className="max-w-5xl space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-display font-bold text-white">Task Pipeline</h2>
          <p className="text-xs text-slate-600 font-mono mt-0.5">{tasks.length} TOTAL TASKS</p>
        </div>
        <button className="btn-volt flex items-center gap-2" onClick={() => setShowCreate(true)}>
          <Plus size={14} strokeWidth={3} />
          ASSIGN TASK
        </button>
      </div>

      {/* Filter tabs */}
      <div className="flex gap-1 bg-obsidian-900 border border-obsidian-700 rounded-xl p-1 w-fit">
        {STATUS_FILTERS.map((s) => (
          <button
            key={s}
            onClick={() => setFilter(s)}
            className={`px-3 py-1.5 rounded-lg text-xs font-mono uppercase tracking-wider transition-all ${
              filter === s
                ? 'bg-obsidian-700 text-white'
                : 'text-slate-600 hover:text-slate-400'
            }`}
          >
            {s}
          </button>
        ))}
      </div>

      {/* Task list */}
      <div className="panel overflow-hidden">
        {loading ? (
          <div className="flex justify-center py-16">
            <Loader2 size={20} className="animate-spin text-volt-400" />
          </div>
        ) : filtered.length === 0 ? (
          <EmptyState
            icon={ListTodo}
            title="No tasks found"
            subtitle={filter !== 'all' ? `No ${filter} tasks` : 'Assign tasks to your agents to get started'}
          />
        ) : (
          <div className="divide-y divide-obsidian-800">
            {filtered.map((task) => (
              <TaskRow
                key={task.id}
                task={task}
                expanded={expanded === task.id}
                onToggle={() => setExpanded(expanded === task.id ? null : task.id)}
                onApprove={() => handleApprove(task.id)}
                onCancel={() => handleCancel(task.id)}
                businessId={active?.id || ''}
              />
            ))}
          </div>
        )}
      </div>

      {showCreate && active && (
        <CreateTaskModal
          businessId={active.id}
          onClose={() => setShowCreate(false)}
          onCreated={() => fetchTasks(active.id)}
        />
      )}
    </div>
  )
}

function TaskRow({ task, expanded, onToggle, onApprove, onCancel, businessId }: any) {
  const [executions, setExecutions] = useState<any[]>([])

  const loadExecutions = async () => {
    if (!expanded) return
    const { data } = await taskApi.executions(task.id, businessId)
    setExecutions(data)
  }

  useEffect(() => { loadExecutions() }, [expanded])

  return (
    <div className="hover:bg-obsidian-800/30 transition-colors">
      <div
        className="px-5 py-3.5 flex items-center gap-4 cursor-pointer"
        onClick={onToggle}
      >
        <StatusBadge status={task.status} />
        <span className="flex-1 text-sm text-white font-sans">{task.title}</span>
        <PriorityBadge priority={task.priority} />
        {task.actual_cost > 0 && (
          <span className="text-[10px] font-mono text-slate-600">${parseFloat(task.actual_cost).toFixed(4)}</span>
        )}
        <span className="text-[10px] font-mono text-slate-700">
          {formatDistanceToNow(new Date(task.created_at), { addSuffix: true })}
        </span>

        {/* Actions */}
        {task.requires_approval && task.status === 'pending' && !task.approved_by && (
          <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
            <button
              onClick={onApprove}
              className="p-1.5 rounded-lg bg-jade-500/10 text-jade-400 hover:bg-jade-500/20 transition-colors"
              title="Approve"
            >
              <Check size={12} />
            </button>
            <button
              onClick={onCancel}
              className="p-1.5 rounded-lg bg-ember-500/10 text-ember-400 hover:bg-ember-500/20 transition-colors"
              title="Cancel"
            >
              <X size={12} />
            </button>
          </div>
        )}

        <ChevronDown
          size={14}
          className={`text-slate-700 transition-transform ${expanded ? 'rotate-180' : ''}`}
        />
      </div>

      {/* Expanded execution steps */}
      {expanded && (
        <div className="px-5 pb-4 border-t border-obsidian-800/60">
          {task.description && (
            <p className="text-xs text-slate-500 font-sans mt-3 mb-3">{task.description}</p>
          )}

          {executions.length > 0 ? (
            <div className="space-y-1.5 mt-3">
              <p className="text-[10px] text-slate-600 font-mono uppercase tracking-wider mb-2">EXECUTION STEPS</p>
              {executions.map((ex: any) => (
                <div key={ex.id} className="flex items-start gap-3 terminal py-2">
                  <span className="text-slate-600">{String(ex.step_number).padStart(2, '0')}</span>
                  <span className={ex.status === 'completed' ? 'text-jade-400' : ex.status === 'failed' ? 'text-ember-400' : 'text-ice-400'}>
                    [{ex.step_type}]
                  </span>
                  {ex.tool_used && <span className="text-volt-400">{ex.tool_used}</span>}
                  <span className="text-slate-500 text-[10px]">
                    {ex.tokens_used > 0 ? `${ex.tokens_used} tokens` : ''}
                    {ex.cost > 0 ? ` · $${parseFloat(ex.cost).toFixed(5)}` : ''}
                  </span>
                  {ex.duration_ms && <span className="text-slate-700">{ex.duration_ms}ms</span>}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-[10px] text-slate-700 font-mono mt-3">NO EXECUTIONS YET</p>
          )}
        </div>
      )}
    </div>
  )
}

function CreateTaskModal({ businessId, onClose, onCreated }: any) {
  const [form, setForm] = useState({
    title: '', description: '', priority: 'normal',
    requires_approval: false,
  })
  const [loading, setLoading] = useState(false)
  const set = (k: string, v: any) => setForm((f) => ({ ...f, [k]: v }))

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      await taskApi.create({ ...form, business_id: businessId })
      onCreated()
      onClose()
    } finally {
      setLoading(false)
    }
  }

  return (
    <Modal open title="Assign New Task" onClose={onClose}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <Input label="Task Title" required value={form.title} onChange={(e) => set('title', e.target.value)} placeholder="Generate 10 outreach emails" />
        <Textarea label="Description" rows={3} value={form.description} onChange={(e) => set('description', e.target.value)} placeholder="Detailed instructions for the agent..." />
        <Select label="Priority" value={form.priority} onChange={(e) => set('priority', e.target.value)}>
          <option value="low">Low</option>
          <option value="normal">Normal</option>
          <option value="high">High</option>
          <option value="critical">Critical</option>
        </Select>
        <label className="flex items-center gap-2 cursor-pointer">
          <input type="checkbox" checked={form.requires_approval} onChange={(e) => set('requires_approval', e.target.checked)} className="accent-volt-400" />
          <span className="text-xs text-slate-400">Require manual approval before execution</span>
        </label>
        <div className="flex gap-3 pt-2">
          <button type="button" className="btn-ghost flex-1" onClick={onClose}>Cancel</button>
          <button type="submit" className="btn-volt flex-1 flex items-center justify-center gap-2" disabled={loading}>
            {loading ? <Loader2 size={14} className="animate-spin" /> : 'ASSIGN TASK'}
          </button>
        </div>
      </form>
    </Modal>
  )
}
