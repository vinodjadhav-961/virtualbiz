// src/components/layout/Layout.tsx
import { Outlet } from 'react-router-dom'
import { Sidebar } from './Sidebar'
import { Topbar } from './Topbar'
import { useBusinessStore } from '../../store/businessStore'
import { useWebSocket } from '../../hooks/useWebSocket'

export function Layout() {
  const active = useBusinessStore((s) => s.active)
  useWebSocket(active?.id || null)

  return (
    <div className="flex h-screen overflow-hidden bg-obsidian-950">
      <Sidebar />
      <div className="flex-1 flex flex-col overflow-hidden">
        <Topbar />
        <main className="flex-1 overflow-y-auto p-6">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
