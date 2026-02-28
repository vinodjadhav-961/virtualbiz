// src/pages/Dashboard.tsx
import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { Plus } from 'lucide-react'
import { BusinessOverview, TaskStatusBoard } from '../components/dashboard/BusinessOverview'
import { AgentPerformance, BudgetTracker } from '../components/dashboard/AgentPerformance'
import { LogsViewer } from '../components/dashboard/LogsViewer'
import { MetricCard } from '../components/ui'
import { useBusinessStore } from '../store/businessStore'
import { useTaskStore } from '../store/businessStore'

export function Dashboard() {
  const { active, fetchAll, loading } = useBusinessStore()
  const { fetchTasks, tasks } = useTaskStore()
  const navigate = useNavigate()

  useEffect(() => { fetchAll() }, [])
  useEffect(() => { if (active) fetchTasks(active.id) }, [active?.id])

  if (loading) return <LoadingState />

  if (!active) {
    return <CreateBusinessPrompt onNavigate={() => navigate('/business/new')} />
  }

  const runningTasks = tasks.filter((t) => t.status === 'running').length
  const completedToday = tasks.filter((t) => t.status === 'completed').length
  const totalCost = tasks.reduce((sum, t) => sum + (t.actual_cost || 0), 0)

  return (
    <div className="space-y-5 max-w-6xl">
      {/* Top metrics row */}
      <div className="grid grid-cols-4 gap-4">
        <MetricCard label="Active Agents" value={runningTasks} sub="CURRENTLY RUNNING" />
        <MetricCard label="Tasks Completed" value={completedToday} sub="THIS SESSION" accent />
        <MetricCard label="Tasks Pending" value={tasks.filter(t => t.status === 'pending').length} sub="IN QUEUE" />
        <MetricCard label="Total Spend" value={`$${totalCost.toFixed(3)}`} sub="EXECUTION COSTS" />
      </div>

      {/* Main content grid */}
      <div className="grid grid-cols-3 gap-4">
        <div className="col-span-2 space-y-4">
          <BusinessOverview />
          <TaskStatusBoard />
        </div>
        <div className="space-y-4">
          <BudgetTracker />
          <AgentPerformance />
        </div>
      </div>

      {/* Logs */}
      <LogsViewer />
    </div>
  )
}

function LoadingState() {
  return (
    <div className="flex items-center justify-center h-64">
      <div className="text-center">
        <div className="w-8 h-8 border border-volt-400/30 border-t-volt-400 rounded-full animate-spin mx-auto mb-3" />
        <p className="text-xs text-slate-600 font-mono">INITIALIZING...</p>
      </div>
    </div>
  )
}

function CreateBusinessPrompt({ onNavigate }: { onNavigate: () => void }) {
  return (
    <div className="flex items-center justify-center h-full">
      <div className="text-center max-w-sm">
        <div className="w-16 h-16 rounded-2xl bg-obsidian-800 border border-obsidian-700 flex items-center justify-center mx-auto mb-5">
          <Plus size={24} className="text-volt-400" />
        </div>
        <h2 className="font-display font-bold text-white text-xl mb-2">No Business Yet</h2>
        <p className="text-sm text-slate-500 mb-5">Create your first virtual business to deploy AI agents and start automating.</p>
        <button className="btn-volt" onClick={onNavigate}>CREATE BUSINESS</button>
      </div>
    </div>
  )
}
