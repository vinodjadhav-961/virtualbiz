// src/pages/Budget.tsx
import { useState, useEffect } from 'react'
import { DollarSign, AlertTriangle, TrendingUp } from 'lucide-react'
import { budgetApi } from '../api/client'
import { useBusinessStore } from '../store/businessStore'
import { ProgressBar, MetricCard } from '../components/ui'

export function Budget() {
  const active = useBusinessStore((s) => s.active)
  const [budgets, setBudgets] = useState<any[]>([])

  useEffect(() => {
    if (!active) return
    budgetApi.get(active.id).then(({ data }) => setBudgets(data))
  }, [active?.id])

  const bizBudget = budgets.find((b) => !b.agent_id && !b.department_id)
  const agentBudgets = budgets.filter((b) => b.agent_id)

  return (
    <div className="max-w-4xl space-y-5">
      <div>
        <h2 className="font-display font-bold text-white">Budget Control</h2>
        <p className="text-xs text-slate-600 font-mono mt-0.5">COST TRACKING & LIMITS</p>
      </div>

      {bizBudget && (
        <div className="grid grid-cols-3 gap-4">
          <MetricCard label="Total Cap" value={`$${parseFloat(bizBudget.total_cap).toFixed(2)}`} sub="MONTHLY LIMIT" />
          <MetricCard label="Amount Spent" value={`$${parseFloat(bizBudget.amount_spent).toFixed(4)}`} sub="THIS PERIOD" accent />
          <MetricCard label="Remaining" value={`$${(parseFloat(bizBudget.total_cap) - parseFloat(bizBudget.amount_spent)).toFixed(2)}`} sub="AVAILABLE" />
        </div>
      )}

      {bizBudget && (
        <div className="panel p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-display text-sm font-bold text-white">Business Monthly Budget</h3>
            {bizBudget.is_over_threshold && (
              <div className="flex items-center gap-1.5 text-ember-400 text-xs font-mono">
                <AlertTriangle size={13} />
                ALERT: {bizBudget.utilization_pct}% USED
              </div>
            )}
          </div>
          <ProgressBar
            value={bizBudget.amount_spent}
            max={bizBudget.total_cap}
            color={bizBudget.utilization_pct > 80 ? 'ember' : bizBudget.utilization_pct > 50 ? 'volt' : 'jade'}
          />
          <div className="flex justify-between text-xs font-mono text-slate-600">
            <span>$0</span>
            <span>{bizBudget.utilization_pct}% utilized</span>
            <span>${parseFloat(bizBudget.total_cap).toFixed(2)}</span>
          </div>
        </div>
      )}

      {agentBudgets.length > 0 && (
        <div className="panel overflow-hidden">
          <div className="px-5 py-4 border-b border-obsidian-700">
            <h3 className="font-display text-sm font-bold text-white">Per-Agent Budgets</h3>
          </div>
          <div className="divide-y divide-obsidian-800">
            {agentBudgets.map((b) => (
              <div key={b.id} className="px-5 py-4">
                <div className="flex justify-between mb-2 text-xs">
                  <span className="text-slate-400 font-mono">{b.agent_id?.slice(0, 8)}...</span>
                  <span className="text-white font-mono">${parseFloat(b.amount_spent).toFixed(4)} / ${parseFloat(b.total_cap).toFixed(2)}</span>
                </div>
                <ProgressBar value={b.amount_spent} max={b.total_cap} color={b.utilization_pct > 80 ? 'ember' : 'ice'} />
              </div>
            ))}
          </div>
        </div>
      )}

      {budgets.length === 0 && (
        <div className="panel p-12 text-center">
          <DollarSign size={24} className="text-slate-700 mx-auto mb-3" />
          <p className="text-sm text-slate-500">No budgets configured</p>
          <p className="text-xs text-slate-700 mt-1 font-mono">Create budgets via the API or during business setup</p>
        </div>
      )}
    </div>
  )
}

// ─────────────────────────────────────────────────────────────────────────────
// src/pages/Logs.tsx
import { useState, useEffect, useCallback } from 'react'
import { FileText, RefreshCw, Search } from 'lucide-react'
import { logsApi } from '../api/client'

const ACTION_COLORS: Record<string, string> = {
  'task.created': 'text-ice-400', 'task.approved': 'text-volt-400',
  'task.completed': 'text-jade-400', 'agent.created': 'text-ice-400',
  'agent.emergency_stop': 'text-ember-400', 'tool.connected': 'text-volt-400',
  'business.created': 'text-jade-400', 'node.registered': 'text-ice-400',
  'department.created': 'text-ice-400',
}

export function Logs() {
  const active = useBusinessStore((s) => s.active)
  const [logs, setLogs] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [search, setSearch] = useState('')

  const fetchLogs = useCallback(async () => {
    if (!active) return
    setLoading(true)
    const { data } = await logsApi.list(active.id, { page_size: 100, action: search || undefined })
    setLogs(data)
    setLoading(false)
  }, [active?.id, search])

  useEffect(() => { fetchLogs() }, [fetchLogs])

  return (
    <div className="max-w-5xl space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-display font-bold text-white">Audit Logs</h2>
          <p className="text-xs text-slate-600 font-mono mt-0.5">IMMUTABLE EVENT HISTORY</p>
        </div>
        <button onClick={fetchLogs} className="btn-ghost flex items-center gap-2">
          <RefreshCw size={13} className={loading ? 'animate-spin' : ''} />
          REFRESH
        </button>
      </div>

      <div className="relative">
        <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-600" />
        <input
          className="w-full bg-obsidian-900 border border-obsidian-700 rounded-xl pl-9 pr-4 py-2.5 text-sm text-white placeholder:text-slate-700 focus:outline-none focus:border-obsidian-600 font-mono"
          placeholder="Filter by action (e.g. task.created)..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </div>

      <div className="panel overflow-hidden">
        <div className="font-mono text-[11px] divide-y divide-obsidian-800/60">
          {logs.length === 0 && (
            <p className="py-12 text-center text-slate-700">NO LOG ENTRIES</p>
          )}
          {logs.map((log) => (
            <div key={log.id} className="flex items-start gap-4 px-5 py-3 hover:bg-obsidian-800/30 transition-colors">
              <span className="text-slate-700 shrink-0 tabular-nums w-20">
                {new Date(log.created_at).toLocaleTimeString()}
              </span>
              <span className={ACTION_COLORS[log.action] || 'text-slate-400'}>
                {log.action}
              </span>
              {log.resource && (
                <span className="text-slate-600">
                  {log.resource}
                  {log.resource_id && ` · ${log.resource_id.slice(0, 8)}`}
                </span>
              )}
              {log.user_id && (
                <span className="text-slate-700">user:{log.user_id.slice(0, 8)}</span>
              )}
              {log.agent_id && (
                <span className="text-slate-700">agent:{log.agent_id.slice(0, 8)}</span>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

// ─────────────────────────────────────────────────────────────────────────────
// src/pages/Nodes.tsx
import { useBusinessStore as useBizStore } from '../store/businessStore'
import { nodeApi } from '../api/client'
import { Server, Cpu, MemoryStick, Wifi } from 'lucide-react'

export function Nodes() {
  const active = useBizStore((s) => s.active)
  const [showRegister, setShowRegister] = useState(false)
  const [nodeName, setNodeName] = useState('')
  const [loading, setLoading] = useState(false)
  const [registered, setRegistered] = useState<any | null>(null)

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!active) return
    setLoading(true)
    try {
      const { data } = await nodeApi.register({ business_id: active.id, node_name: nodeName })
      setRegistered(data)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="max-w-4xl space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-display font-bold text-white">Execution Nodes</h2>
          <p className="text-xs text-slate-600 font-mono mt-0.5">VPS AGENT RUNNERS</p>
        </div>
        <button className="btn-volt flex items-center gap-2" onClick={() => setShowRegister(true)}>
          <Plus size={14} strokeWidth={3} />
          REGISTER NODE
        </button>
      </div>

      <div className="panel p-6 space-y-4">
        <h3 className="font-display text-sm font-bold text-white">What is an Execution Node?</h3>
        <p className="text-xs text-slate-500 leading-relaxed">
          An execution node is a Python process that runs on your VPS or server.
          It pulls tasks from this control plane, runs them using your local Ollama LLM,
          and reports results back securely. Your data and AI inference stay on your hardware.
        </p>
        <div className="grid grid-cols-3 gap-3 pt-2">
          {[
            { icon: Server, label: 'Your VPS', desc: 'Runs on hardware you own' },
            { icon: Cpu, label: 'Local LLM', desc: 'Ollama with any model' },
            { icon: Wifi, label: 'Secure Link', desc: 'Signed API tokens' },
          ].map(({ icon: Icon, label, desc }) => (
            <div key={label} className="panel-sm p-3 text-center">
              <Icon size={16} className="text-ice-400 mx-auto mb-2" />
              <p className="text-xs text-white font-medium">{label}</p>
              <p className="text-[10px] text-slate-600 mt-0.5">{desc}</p>
            </div>
          ))}
        </div>
      </div>

      {showRegister && !registered && (
        <div className="panel p-6">
          <h3 className="font-display text-sm font-bold text-white mb-4">Register New Node</h3>
          <form onSubmit={handleRegister} className="space-y-4 max-w-sm">
            <Input label="Node Name" required value={nodeName} onChange={(e) => setNodeName(e.target.value)} placeholder="my-vps-node-01" />
            <button type="submit" className="btn-volt flex items-center justify-center gap-2 w-full" disabled={loading}>
              {loading ? <Loader2 size={14} className="animate-spin" /> : 'REGISTER & GET TOKEN'}
            </button>
          </form>
        </div>
      )}

      {registered && (
        <div className="panel p-6 border-volt-400/20">
          <div className="flex items-center gap-2 mb-4">
            <CheckCircle size={16} className="text-jade-400" />
            <h3 className="font-display text-sm font-bold text-white">Node Registered!</h3>
          </div>
          <p className="text-xs text-ember-400 font-mono mb-3">⚠ Copy these credentials now — the token will NOT be shown again.</p>
          <div className="space-y-3">
            {[
              { label: 'NODE_ID', value: registered.node_id },
              { label: 'NODE_TOKEN', value: registered.api_token },
            ].map(({ label, value }) => (
              <div key={label}>
                <p className="text-[10px] text-slate-600 font-mono mb-1">{label}</p>
                <div className="terminal break-all select-all">{value}</div>
              </div>
            ))}
          </div>
          <div className="mt-4 terminal text-slate-400">
            <span className="text-volt-400">$</span> curl -sSL https://get.virtualbiz.io/install.sh | bash<br />
            <span className="text-slate-600"># Then edit /opt/virtualbiz-node/.env with the above credentials</span>
          </div>
        </div>
      )}
    </div>
  )
}
