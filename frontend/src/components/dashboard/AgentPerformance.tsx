// src/components/dashboard/AgentPerformance.tsx
import { useState, useEffect } from 'react'
import { Bot, CircleStop, Play } from 'lucide-react'
import { StatusBadge, ProgressBar } from '../ui'
import { agentApi, deptApi } from '../../api/client'
import { useBusinessStore } from '../../store/businessStore'

export function AgentPerformance() {
  const active = useBusinessStore((s) => s.active)
  const [agents, setAgents] = useState<any[]>([])

  useEffect(() => {
    if (!active) return
    deptApi.list(active.id).then(async ({ data: depts }) => {
      const all: any[] = []
      for (const d of depts) {
        const { data: ag } = await agentApi.list(d.id, active.id)
        all.push(...ag.map((a: any) => ({ ...a, dept_name: d.name })))
      }
      setAgents(all)
    })
  }, [active?.id])

  return (
    <div className="panel animate-slide-up" style={{ animationDelay: '150ms' }}>
      <div className="px-5 py-4 border-b border-obsidian-700">
        <h3 className="font-display text-sm font-bold text-white">Active Agents</h3>
      </div>
      <div className="divide-y divide-obsidian-800">
        {agents.length === 0 && (
          <p className="px-5 py-8 text-center text-xs text-slate-600 font-mono">NO AGENTS DEPLOYED</p>
        )}
        {agents.slice(0, 5).map((a) => {
          const spent = parseFloat(a.budget_spent) || 0
          const cap = parseFloat(a.budget_cap) || 1
          return (
            <div key={a.id} className="px-5 py-4 hover:bg-obsidian-800/50 transition-colors">
              <div className="flex items-start gap-3">
                <div className="w-7 h-7 rounded-lg bg-ice-400/10 border border-ice-500/20 flex items-center justify-center shrink-0">
                  <Bot size={13} className="text-ice-400" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm text-white font-medium truncate">{a.name}</span>
                    <StatusBadge status={a.status} />
                  </div>
                  <p className="text-[10px] text-slate-600 font-mono mt-0.5">{a.role} · {a.dept_name}</p>
                  <div className="mt-2 space-y-1">
                    <div className="flex justify-between text-[10px] font-mono text-slate-600">
                      <span>BUDGET</span>
                      <span>${spent.toFixed(3)} / ${cap.toFixed(2)}</span>
                    </div>
                    <ProgressBar
                      value={spent}
                      max={cap}
                      color={spent / cap > 0.8 ? 'ember' : 'ice'}
                    />
                  </div>
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

// ─────────────────────────────────────────────────────────────────────────────
// src/components/dashboard/BudgetTracker.tsx
import { useState, useEffect } from 'react'
import { DollarSign, AlertTriangle } from 'lucide-react'
import { budgetApi } from '../../api/client'

export function BudgetTracker() {
  const active = useBusinessStore((s) => s.active)
  const [budgets, setBudgets] = useState<any[]>([])

  useEffect(() => {
    if (!active) return
    budgetApi.get(active.id).then(({ data }) => setBudgets(data))
  }, [active?.id])

  const bizBudget = budgets.find((b) => !b.agent_id && !b.department_id)

  return (
    <div className="panel p-5 animate-slide-up" style={{ animationDelay: '200ms' }}>
      <div className="flex items-center gap-2 mb-4">
        <DollarSign size={14} className="text-volt-400" />
        <h3 className="font-display text-sm font-bold text-white">Budget</h3>
      </div>

      {bizBudget ? (
        <div className="space-y-4">
          <div>
            <div className="flex justify-between text-xs mb-2">
              <span className="text-slate-500 font-mono">MONTHLY SPEND</span>
              <span className="text-white font-mono">
                ${parseFloat(bizBudget.amount_spent).toFixed(2)} / ${parseFloat(bizBudget.total_cap).toFixed(2)}
              </span>
            </div>
            <ProgressBar
              value={bizBudget.amount_spent}
              max={bizBudget.total_cap}
              color={bizBudget.utilization_pct > 80 ? 'ember' : 'jade'}
            />
          </div>

          <div className="flex items-center justify-between text-xs">
            <span className="text-slate-600 font-mono">{bizBudget.utilization_pct}% UTILIZED</span>
            {bizBudget.is_over_threshold && (
              <div className="flex items-center gap-1 text-ember-400">
                <AlertTriangle size={11} />
                <span className="font-mono text-[10px]">ALERT THRESHOLD</span>
              </div>
            )}
          </div>
        </div>
      ) : (
        <p className="text-xs text-slate-600 font-mono">NO BUDGET CONFIGURED</p>
      )}
    </div>
  )
}
