// src/store/businessStore.ts
import { create } from 'zustand'
import { businessApi } from '../api/client'

interface Business {
  id: string
  name: string
  mission: string
  industry: string
  monthly_revenue_goal: number
  status: string
}

interface BusinessState {
  businesses: Business[]
  active: Business | null
  loading: boolean
  fetchAll: () => Promise<void>
  setActive: (b: Business) => void
  create: (d: any) => Promise<Business>
}

export const useBusinessStore = create<BusinessState>((set, get) => ({
  businesses: [],
  active: null,
  loading: false,

  fetchAll: async () => {
    set({ loading: true })
    const { data } = await businessApi.list()
    const businesses = data
    const active = businesses[0] || null
    set({ businesses, active, loading: false })
  },

  setActive: (b) => set({ active: b }),

  create: async (d) => {
    const { data } = await businessApi.create(d)
    set((s) => ({ businesses: [...s.businesses, data], active: data }))
    return data
  },
}))

// src/store/taskStore.ts
import { create as createTask } from 'zustand'
import { taskApi } from '../api/client'

interface Task {
  id: string
  title: string
  status: string
  priority: string
  agent_id: string | null
  created_at: string
  actual_cost: number
}

interface TaskState {
  tasks: Task[]
  loading: boolean
  fetchTasks: (bizId: string) => Promise<void>
  addTask: (t: Task) => void
  updateTask: (id: string, update: Partial<Task>) => void
}

export const useTaskStore = createTask<TaskState>((set) => ({
  tasks: [],
  loading: false,

  fetchTasks: async (bizId) => {
    set({ loading: true })
    const { data } = await taskApi.list(bizId)
    set({ tasks: data, loading: false })
  },

  addTask: (t) => set((s) => ({ tasks: [t, ...s.tasks] })),

  updateTask: (id, update) =>
    set((s) => ({
      tasks: s.tasks.map((t) => (t.id === id ? { ...t, ...update } : t)),
    })),
}))
