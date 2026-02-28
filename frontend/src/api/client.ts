// src/api/client.ts
import axios from 'axios'

const BASE = import.meta.env.VITE_API_URL || '/api/v1'

export const api = axios.create({ baseURL: BASE })

// Inject JWT on every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// Auto-refresh on 401
api.interceptors.response.use(
  (res) => res,
  async (err) => {
    const original = err.config
    if (err.response?.status === 401 && !original._retry) {
      original._retry = true
      const refresh = localStorage.getItem('refresh_token')
      if (refresh) {
        try {
          const { data } = await axios.post(`${BASE}/auth/refresh`, { refresh_token: refresh })
          localStorage.setItem('access_token', data.access_token)
          localStorage.setItem('refresh_token', data.refresh_token)
          original.headers.Authorization = `Bearer ${data.access_token}`
          return api(original)
        } catch {
          localStorage.clear()
          window.location.href = '/login'
        }
      }
    }
    return Promise.reject(err)
  }
)

// ── Auth ─────────────────────────────────────────────────────────────────────
export const authApi = {
  register: (d: { email: string; full_name: string; password: string }) =>
    api.post('/auth/register', d),
  login: (d: { email: string; password: string }) =>
    api.post('/auth/login', d),
  me: () => api.get('/auth/me'),
}

// ── Business ──────────────────────────────────────────────────────────────────
export const businessApi = {
  list: () => api.get('/business'),
  create: (d: any) => api.post('/business', d),
  get: (id: string) => api.get(`/business/${id}`),
  update: (id: string, d: any) => api.put(`/business/${id}`, d),
  delete: (id: string) => api.delete(`/business/${id}`),
}

// ── Departments ───────────────────────────────────────────────────────────────
export const deptApi = {
  list: (bizId: string) => api.get(`/business/${bizId}/departments`),
  create: (bizId: string, d: any) => api.post(`/business/${bizId}/departments`, d),
  update: (id: string, bizId: string, d: any) =>
    api.put(`/departments/${id}`, d, { params: { business_id: bizId } }),
  delete: (id: string, bizId: string) =>
    api.delete(`/departments/${id}`, { params: { business_id: bizId } }),
}

// ── Agents ────────────────────────────────────────────────────────────────────
export const agentApi = {
  list: (deptId: string, bizId: string) =>
    api.get(`/departments/${deptId}/agents`, { params: { business_id: bizId } }),
  create: (deptId: string, bizId: string, d: any) =>
    api.post(`/departments/${deptId}/agents`, d, { params: { business_id: bizId } }),
  get: (id: string, bizId: string) =>
    api.get(`/agents/${id}`, { params: { business_id: bizId } }),
  update: (id: string, bizId: string, d: any) =>
    api.put(`/agents/${id}`, d, { params: { business_id: bizId } }),
  stop: (id: string, bizId: string) =>
    api.post(`/agents/${id}/stop`, {}, { params: { business_id: bizId } }),
  delete: (id: string, bizId: string) =>
    api.delete(`/agents/${id}`, { params: { business_id: bizId } }),
}

// ── Tasks ─────────────────────────────────────────────────────────────────────
export const taskApi = {
  list: (bizId: string, params?: any) =>
    api.get('/tasks', { params: { business_id: bizId, ...params } }),
  create: (d: any) => api.post('/tasks', d),
  get: (id: string, bizId: string) =>
    api.get(`/tasks/${id}`, { params: { business_id: bizId } }),
  approve: (id: string, bizId: string) =>
    api.post(`/tasks/${id}/approve`, {}, { params: { business_id: bizId } }),
  cancel: (id: string, bizId: string) =>
    api.post(`/tasks/${id}/cancel`, {}, { params: { business_id: bizId } }),
  executions: (id: string, bizId: string) =>
    api.get(`/tasks/${id}/executions`, { params: { business_id: bizId } }),
}

// ── Tools ─────────────────────────────────────────────────────────────────────
export const toolApi = {
  list: (bizId: string) => api.get(`/business/${bizId}/tools`),
  connect: (bizId: string, d: any) => api.post(`/business/${bizId}/tools`, d),
  delete: (id: string, bizId: string) =>
    api.delete(`/tools/${id}`, { params: { business_id: bizId } }),
}

// ── Budget ────────────────────────────────────────────────────────────────────
export const budgetApi = {
  get: (bizId: string) => api.get(`/budget/business/${bizId}`),
}

// ── Logs ──────────────────────────────────────────────────────────────────────
export const logsApi = {
  list: (bizId: string, params?: any) =>
    api.get('/logs', { params: { business_id: bizId, ...params } }),
}

// ── Nodes ─────────────────────────────────────────────────────────────────────
export const nodeApi = {
  register: (d: any) => api.post('/execution-node/register', d),
}
