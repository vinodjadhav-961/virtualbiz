// src/pages/Login.tsx
import { useState } from 'react'
import { useNavigate, Link } from 'react-router-dom'
import { Zap, ArrowRight, Loader2 } from 'lucide-react'
import { useAuthStore } from '../store/authStore'
import { authApi } from '../api/client'

export function Login() {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const { login, fetchMe } = useAuthStore()
  const navigate = useNavigate()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      if (mode === 'register') {
        await authApi.register({ email, full_name: fullName, password })
      }
      await login(email, password)
      navigate('/')
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Authentication failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-obsidian-950 flex items-center justify-center p-6 relative overflow-hidden">
      {/* Grid background */}
      <div
        className="absolute inset-0 opacity-[0.03]"
        style={{
          backgroundImage: `
            linear-gradient(rgba(200,255,71,1) 1px, transparent 1px),
            linear-gradient(90deg, rgba(200,255,71,1) 1px, transparent 1px)
          `,
          backgroundSize: '48px 48px',
        }}
      />

      {/* Glow orb */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-96 h-96 rounded-full bg-volt-400/3 blur-3xl pointer-events-none" />

      <div className="relative w-full max-w-sm animate-slide-up">
        {/* Brand */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-volt-400 mb-4 shadow-volt">
            <Zap size={24} className="text-obsidian-950" strokeWidth={3} />
          </div>
          <h1 className="font-display font-bold text-2xl text-white tracking-tight">VirtualBiz</h1>
          <p className="text-xs text-slate-600 font-mono mt-1">AI BUSINESS OPERATING SYSTEM</p>
        </div>

        {/* Card */}
        <div className="panel p-7">
          {/* Mode toggle */}
          <div className="flex bg-obsidian-800 rounded-lg p-1 mb-6">
            {(['login', 'register'] as const).map((m) => (
              <button
                key={m}
                onClick={() => setMode(m)}
                className={`flex-1 py-1.5 text-xs font-display font-bold rounded-md transition-all ${
                  mode === m
                    ? 'bg-obsidian-700 text-white shadow-sm'
                    : 'text-slate-500 hover:text-slate-400'
                }`}
              >
                {m === 'login' ? 'SIGN IN' : 'REGISTER'}
              </button>
            ))}
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'register' && (
              <div className="flex flex-col gap-1.5">
                <label className="text-[10px] text-slate-500 font-mono uppercase tracking-wider">Full Name</label>
                <input
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Ada Lovelace"
                  className="bg-obsidian-800 border border-obsidian-700 text-white text-sm rounded-lg px-3 py-2.5 placeholder:text-slate-700 focus:outline-none focus:border-volt-400/50 transition-colors"
                />
              </div>
            )}

            <div className="flex flex-col gap-1.5">
              <label className="text-[10px] text-slate-500 font-mono uppercase tracking-wider">Email</label>
              <input
                type="email" required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="ada@company.io"
                className="bg-obsidian-800 border border-obsidian-700 text-white text-sm rounded-lg px-3 py-2.5 placeholder:text-slate-700 focus:outline-none focus:border-volt-400/50 transition-colors"
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <label className="text-[10px] text-slate-500 font-mono uppercase tracking-wider">Password</label>
              <input
                type="password" required minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="bg-obsidian-800 border border-obsidian-700 text-white text-sm rounded-lg px-3 py-2.5 placeholder:text-slate-700 focus:outline-none focus:border-volt-400/50 transition-colors"
              />
            </div>

            {error && (
              <div className="bg-ember-500/10 border border-ember-500/30 rounded-lg px-3 py-2.5">
                <p className="text-ember-400 text-xs font-mono">{error}</p>
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="btn-volt w-full flex items-center justify-center gap-2 py-3 mt-2"
            >
              {loading ? (
                <Loader2 size={15} className="animate-spin" />
              ) : (
                <>
                  {mode === 'login' ? 'LAUNCH DASHBOARD' : 'CREATE ACCOUNT'}
                  <ArrowRight size={14} strokeWidth={2.5} />
                </>
              )}
            </button>
          </form>
        </div>

        <p className="text-center text-[10px] text-slate-700 font-mono mt-6">
          AI AGENTS · LOCAL LLM · ENTERPRISE READY
        </p>
      </div>
    </div>
  )
}
