// src/components/layout/Sidebar.tsx
import { NavLink, useNavigate } from 'react-router-dom'
import {
  LayoutDashboard, Building2, Users, Bot, ListTodo,
  Plug, DollarSign, FileText, Server, LogOut, Zap
} from 'lucide-react'
import { useAuthStore } from '../../store/authStore'
import { useBusinessStore } from '../../store/businessStore'
import clsx from 'clsx'

const NAV = [
  { to: '/',           icon: LayoutDashboard, label: 'Overview' },
  { to: '/agents',     icon: Bot,             label: 'Agents' },
  { to: '/tasks',      icon: ListTodo,        label: 'Tasks' },
  { to: '/tools',      icon: Plug,            label: 'Tools' },
  { to: '/budget',     icon: DollarSign,      label: 'Budget' },
  { to: '/logs',       icon: FileText,        label: 'Audit Logs' },
  { to: '/nodes',      icon: Server,          label: 'VPS Nodes' },
]

export function Sidebar() {
  const logout = useAuthStore((s) => s.logout)
  const user = useAuthStore((s) => s.user)
  const { businesses, active, setActive } = useBusinessStore()

  return (
    <aside className="w-56 shrink-0 flex flex-col bg-obsidian-900 border-r border-obsidian-700 h-screen sticky top-0">
      {/* Logo */}
      <div className="px-5 py-5 border-b border-obsidian-700">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded bg-volt-400 flex items-center justify-center">
            <Zap size={14} className="text-obsidian-950" strokeWidth={3} />
          </div>
          <span className="font-display text-sm font-bold tracking-tight text-white">VirtualBiz</span>
        </div>
        <p className="text-[10px] text-slate-600 font-mono mt-1 ml-9">AI BUSINESS OS</p>
      </div>

      {/* Business selector */}
      {businesses.length > 0 && (
        <div className="px-3 py-3 border-b border-obsidian-700">
          <p className="text-[10px] text-slate-600 uppercase tracking-widest mb-2 px-2">Workspace</p>
          <select
            className="w-full bg-obsidian-800 border border-obsidian-700 text-white text-xs rounded-lg px-3 py-2 font-sans focus:outline-none focus:border-volt-400/50 cursor-pointer"
            value={active?.id || ''}
            onChange={(e) => {
              const b = businesses.find((x) => x.id === e.target.value)
              if (b) setActive(b)
            }}
          >
            {businesses.map((b) => (
              <option key={b.id} value={b.id}>{b.name}</option>
            ))}
          </select>
        </div>
      )}

      {/* Nav */}
      <nav className="flex-1 px-3 py-4 space-y-0.5 overflow-y-auto">
        {NAV.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            className={({ isActive }) =>
              clsx(
                'flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-all duration-150 group',
                isActive
                  ? 'bg-volt-400/10 text-volt-400 font-medium'
                  : 'text-slate-500 hover:text-white hover:bg-obsidian-800'
              )
            }
          >
            {({ isActive }) => (
              <>
                <Icon size={15} strokeWidth={isActive ? 2 : 1.5} />
                <span className="font-sans">{label}</span>
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {/* User footer */}
      <div className="px-3 py-3 border-t border-obsidian-700">
        <div className="flex items-center gap-3 px-2 py-2">
          <div className="w-7 h-7 rounded-full bg-volt-400/20 flex items-center justify-center text-volt-400 text-xs font-display font-bold">
            {user?.full_name?.[0] || '?'}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-xs text-white font-medium truncate">{user?.full_name}</p>
            <p className="text-[10px] text-slate-600 truncate">{user?.email}</p>
          </div>
          <button
            onClick={logout}
            className="text-slate-600 hover:text-ember-400 transition-colors"
            title="Sign out"
          >
            <LogOut size={14} />
          </button>
        </div>
      </div>
    </aside>
  )
}
