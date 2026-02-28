// src/pages/Agents.tsx
import { useState, useEffect } from 'react'
import { Bot, Plus, CircleStop, Cpu, Thermometer, Loader2 } from 'lucide-react'
import { agentApi, deptApi } from '../api/client'
import { useBusinessStore } from '../store/businessStore'
import { StatusBadge, EmptyState, Modal, Input, Select, ProgressBar } from '../components/ui'

export function Agents() {
  const active = useBusinessStore((s) => s.active)
  const [agents, setAgents] = useState<any[]>([])
  const [depts, setDepts] = useState<any[]>([])
  const [showModal, setShowModal] = useState(false)
  const [loading, setLoading] = useState(true)
  const [stopping, setStopping] = useState<string | null>(null)

  const loadAgents = async () => {
    if (!active) return
    setLoading(true)
    const { data: ds } = await deptApi.list(active.id)
    setDepts(ds)
    const all: any[] = []
    for (const d of ds) {
      const { data: ag } = await agentApi.list(d.id, active.id)
      all.push(...ag.map((a: any) => ({ ...a, dept_name: d.name })))
    }
    setAgents(all)
    setLoading(false)
  }

  useEffect(() => { loadAgents() }, [active?.id])

  const handleStop = async (agent: any) => {
    setStopping(agent.id)
    await agentApi.stop(agent.id, active!.id)
    await loadAgents()
    setStopping(null)
  }

  return (
    <div className="max-w-5xl space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-display font-bold text-white">Agent Fleet</h2>
          <p className="text-xs text-slate-600 font-mono mt-0.5">{agents.length} AGENTS CONFIGURED</p>
        </div>
        <button className="btn-volt flex items-center gap-2" onClick={() => setShowModal(true)}>
          <Plus size={14} strokeWidth={3} />
          DEPLOY AGENT
        </button>
      </div>

      {loading ? (
        <div className="flex items-center justify-center py-16">
          <Loader2 size={20} className="animate-spin text-volt-400" />
        </div>
      ) : agents.length === 0 ? (
        <EmptyState
          icon={Bot}
          title="No agents deployed"
          subtitle="Deploy AI agents to automate your business operations"
          action={<button className="btn-volt" onClick={() => setShowModal(true)}>DEPLOY AGENT</button>}
        />
      ) : (
        <div className="grid grid-cols-2 gap-4">
          {agents.map((agent) => (
            <AgentCard key={agent.id} agent={agent} onStop={handleStop} stopping={stopping} />
          ))}
        </div>
      )}

      {showModal && (
        <CreateAgentModal
          depts={depts}
          businessId={active!.id}
          onClose={() => setShowModal(false)}
          onCreated={loadAgents}
        />
      )}
    </div>
  )
}

function AgentCard({ agent, onStop, stopping }: any) {
  const isStopping = stopping === agent.id
  const spent = parseFloat(agent.budget_spent) || 0
  const cap = parseFloat(agent.budget_cap) || 1

  return (
    <div className="panel p-5 space-y-4 animate-slide-up hover:border-obsidian-600 transition-colors">
      <div className="flex items-start justify-between">
        <div className="flex items-start gap-3">
          <div className="w-9 h-9 rounded-xl bg-ice-400/10 border border-ice-500/20 flex items-center justify-center shrink-0">
            <Bot size={16} className="text-ice-400" />
          </div>
          <div>
            <p className="font-medium text-white text-sm">{agent.name}</p>
            <p className="text-[10px] text-slate-600 font-mono">{agent.role}</p>
            <p className="text-[10px] text-slate-700 font-mono mt-0.5">{agent.dept_name}</p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge status={agent.status} />
          {agent.status === 'running' && (
            <button
              onClick={() => onStop(agent)}
              disabled={isStopping}
              className="text-ember-400 hover:text-ember-300 transition-colors"
              title="Emergency stop"
            >
              {isStopping
                ? <Loader2 size={14} className="animate-spin" />
                : <CircleStop size={14} />}
            </button>
          )}
        </div>
      </div>

      {/* LLM config */}
      <div className="grid grid-cols-3 gap-3">
        <div className="panel-sm px-3 py-2 text-center">
          <p className="text-[10px] text-slate-600 font-mono">MODEL</p>
          <p className="text-xs text-white font-mono mt-0.5">{agent.model_name}</p>
        </div>
        <div className="panel-sm px-3 py-2 text-center">
          <div className="flex items-center justify-center gap-1">
            <Thermometer size={10} className="text-slate-600" />
            <p className="text-[10px] text-slate-600 font-mono">TEMP</p>
          </div>
          <p className="text-xs text-white font-mono mt-0.5">{agent.temperature}</p>
        </div>
        <div className="panel-sm px-3 py-2 text-center">
          <p className="text-[10px] text-slate-600 font-mono">TOKENS</p>
          <p className="text-xs text-white font-mono mt-0.5">{agent.max_tokens}</p>
        </div>
      </div>

      {/* Budget */}
      <div className="space-y-1.5">
        <div className="flex justify-between text-[10px] font-mono text-slate-600">
          <span>BUDGET USED</span>
          <span>${spent.toFixed(4)} / ${cap.toFixed(2)}</span>
        </div>
        <ProgressBar value={spent} max={cap} color={spent / cap > 0.8 ? 'ember' : 'ice'} />
      </div>

      {/* Flags */}
      <div className="flex gap-2 flex-wrap">
        {agent.memory_enabled && (
          <span className="text-[10px] font-mono text-jade-400 border border-jade-500/20 bg-jade-500/5 px-2 py-0.5 rounded">MEMORY ON</span>
        )}
        {agent.manual_approval && (
          <span className="text-[10px] font-mono text-volt-400 border border-volt-400/20 bg-volt-400/5 px-2 py-0.5 rounded">APPROVAL REQ</span>
        )}
        {agent.emergency_stop && (
          <span className="text-[10px] font-mono text-ember-400 border border-ember-500/20 bg-ember-500/5 px-2 py-0.5 rounded">STOPPED</span>
        )}
      </div>
    </div>
  )
}

function CreateAgentModal({ depts, businessId, onClose, onCreated }: any) {
  const [form, setForm] = useState({
    name: '', role: '', dept_id: depts[0]?.id || '',
    model_type: 'local', model_name: 'llama3',
    temperature: '0.7', max_tokens: '2048',
    budget_cap: '5.00', memory_enabled: true,
    manual_approval: false, system_prompt: '',
  })
  const [loading, setLoading] = useState(false)

  const set = (k: string, v: any) => setForm((f) => ({ ...f, [k]: v }))

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      await agentApi.create(form.dept_id, businessId, {
        ...form,
        temperature: parseFloat(form.temperature),
        max_tokens: parseInt(form.max_tokens),
        budget_cap: parseFloat(form.budget_cap),
      })
      onCreated()
      onClose()
    } finally {
      setLoading(false)
    }
  }

  return (
    <Modal open title="Deploy New Agent" onClose={onClose}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="grid grid-cols-2 gap-3">
          <Input label="Agent Name" required value={form.name} onChange={(e) => set('name', e.target.value)} placeholder="Sales Bot" />
          <Input label="Role" required value={form.role} onChange={(e) => set('role', e.target.value)} placeholder="Sales Representative" />
        </div>

        <Select label="Department" value={form.dept_id} onChange={(e) => set('dept_id', e.target.value)}>
          {depts.map((d: any) => <option key={d.id} value={d.id}>{d.name}</option>)}
        </Select>

        <div className="grid grid-cols-2 gap-3">
          <Select label="Model Type" value={form.model_type} onChange={(e) => set('model_type', e.target.value)}>
            <option value="local">Local (Ollama)</option>
            <option value="cloud">Cloud Fallback</option>
          </Select>
          <Input label="Model Name" value={form.model_name} onChange={(e) => set('model_name', e.target.value)} placeholder="llama3" />
        </div>

        <div className="grid grid-cols-3 gap-3">
          <Input label="Temperature" type="number" step="0.1" min="0" max="2" value={form.temperature} onChange={(e) => set('temperature', e.target.value)} />
          <Input label="Max Tokens" type="number" value={form.max_tokens} onChange={(e) => set('max_tokens', e.target.value)} />
          <Input label="Budget Cap ($)" type="number" step="0.01" value={form.budget_cap} onChange={(e) => set('budget_cap', e.target.value)} />
        </div>

        <div className="flex gap-4">
          <label className="flex items-center gap-2 cursor-pointer">
            <input type="checkbox" checked={form.memory_enabled} onChange={(e) => set('memory_enabled', e.target.checked)} className="accent-volt-400" />
            <span className="text-xs text-slate-400">Memory enabled</span>
          </label>
          <label className="flex items-center gap-2 cursor-pointer">
            <input type="checkbox" checked={form.manual_approval} onChange={(e) => set('manual_approval', e.target.checked)} className="accent-volt-400" />
            <span className="text-xs text-slate-400">Require approval</span>
          </label>
        </div>

        <div className="flex gap-3 pt-2">
          <button type="button" className="btn-ghost flex-1" onClick={onClose}>Cancel</button>
          <button type="submit" className="btn-volt flex-1 flex items-center justify-center gap-2" disabled={loading}>
            {loading ? <Loader2 size={14} className="animate-spin" /> : 'DEPLOY AGENT'}
          </button>
        </div>
      </form>
    </Modal>
  )
}
