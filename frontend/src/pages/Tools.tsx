// src/pages/Tools.tsx
import { useState, useEffect } from 'react'
import { Plug, Plus, Trash2, CheckCircle, Loader2 } from 'lucide-react'
import { toolApi } from '../api/client'
import { useBusinessStore } from '../store/businessStore'
import { StatusBadge, EmptyState, Modal, Input, Select } from '../components/ui'

const TOOL_ICONS: Record<string, string> = {
  gmail: '📧', stripe: '💳', webhook: '🔗', http: '🌐',
}

export function Tools() {
  const active = useBusinessStore((s) => s.active)
  const [tools, setTools] = useState<any[]>([])
  const [showModal, setShowModal] = useState(false)
  const [loading, setLoading] = useState(true)

  const load = async () => {
    if (!active) return
    setLoading(true)
    const { data } = await toolApi.list(active.id)
    setTools(data)
    setLoading(false)
  }

  useEffect(() => { load() }, [active?.id])

  const handleDelete = async (id: string) => {
    if (!active || !confirm('Disconnect this tool?')) return
    await toolApi.delete(id, active.id)
    load()
  }

  return (
    <div className="max-w-4xl space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="font-display font-bold text-white">Tool Integrations</h2>
          <p className="text-xs text-slate-600 font-mono mt-0.5">{tools.length} CONNECTED</p>
        </div>
        <button className="btn-volt flex items-center gap-2" onClick={() => setShowModal(true)}>
          <Plus size={14} strokeWidth={3} />
          CONNECT TOOL
        </button>
      </div>

      {loading ? (
        <div className="flex justify-center py-16"><Loader2 size={20} className="animate-spin text-volt-400" /></div>
      ) : tools.length === 0 ? (
        <EmptyState icon={Plug} title="No tools connected" subtitle="Connect Gmail, Stripe, webhooks, and more to power your agents" action={<button className="btn-volt" onClick={() => setShowModal(true)}>CONNECT TOOL</button>} />
      ) : (
        <div className="grid grid-cols-2 gap-4">
          {tools.map((tool) => (
            <div key={tool.id} className="panel p-5 flex items-center gap-4 hover:border-obsidian-600 transition-colors animate-slide-up">
              <span className="text-3xl">{TOOL_ICONS[tool.tool_name] || '🔧'}</span>
              <div className="flex-1 min-w-0">
                <p className="font-medium text-white text-sm">{tool.display_name || tool.tool_name}</p>
                <p className="text-[10px] text-slate-600 font-mono uppercase">{tool.tool_name}</p>
                {tool.last_used_at && (
                  <p className="text-[10px] text-slate-700 font-mono mt-0.5">
                    Last used: {new Date(tool.last_used_at).toLocaleDateString()}
                  </p>
                )}
              </div>
              <div className="flex items-center gap-2">
                <StatusBadge status={tool.status} />
                <button onClick={() => handleDelete(tool.id)} className="text-slate-700 hover:text-ember-400 transition-colors ml-2">
                  <Trash2 size={13} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {showModal && active && (
        <ConnectToolModal businessId={active.id} onClose={() => setShowModal(false)} onConnected={load} />
      )}
    </div>
  )
}

function ConnectToolModal({ businessId, onClose, onConnected }: any) {
  const [toolName, setToolName] = useState('gmail')
  const [displayName, setDisplayName] = useState('')
  const [accessToken, setAccessToken] = useState('')
  const [senderEmail, setSenderEmail] = useState('')
  const [secretKey, setSecretKey] = useState('')
  const [webhookUrl, setWebhookUrl] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setLoading(true)
    try {
      const credentials: any = {}
      if (toolName === 'gmail') { credentials.access_token = accessToken; credentials.sender_email = senderEmail }
      if (toolName === 'stripe') { credentials.secret_key = secretKey }
      await toolApi.connect(businessId, { tool_name: toolName, display_name: displayName || toolName, credentials })
      onConnected()
      onClose()
    } finally {
      setLoading(false)
    }
  }

  return (
    <Modal open title="Connect Tool" onClose={onClose}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <Select label="Tool Type" value={toolName} onChange={(e) => setToolName(e.target.value)}>
          <option value="gmail">Gmail</option>
          <option value="stripe">Stripe</option>
          <option value="webhook">Webhook</option>
          <option value="http">Generic HTTP</option>
        </Select>
        <Input label="Display Name" value={displayName} onChange={(e) => setDisplayName(e.target.value)} placeholder={`My ${toolName}`} />
        {toolName === 'gmail' && (<>
          <Input label="OAuth2 Access Token" required value={accessToken} onChange={(e) => setAccessToken(e.target.value)} placeholder="ya29.xxx" />
          <Input label="Sender Email" required type="email" value={senderEmail} onChange={(e) => setSenderEmail(e.target.value)} placeholder="you@gmail.com" />
        </>)}
        {toolName === 'stripe' && (
          <Input label="Stripe Secret Key" required value={secretKey} onChange={(e) => setSecretKey(e.target.value)} placeholder="sk_live_..." />
        )}
        {toolName === 'webhook' && (
          <Input label="Webhook URL" required value={webhookUrl} onChange={(e) => setWebhookUrl(e.target.value)} placeholder="https://hooks.zapier.com/..." />
        )}
        <div className="bg-obsidian-800/50 border border-obsidian-700 rounded-lg px-3 py-2.5 flex items-center gap-2">
          <CheckCircle size={12} className="text-jade-400 shrink-0" />
          <p className="text-[10px] text-slate-500 font-mono">Credentials are encrypted at rest using AES-256</p>
        </div>
        <div className="flex gap-3 pt-2">
          <button type="button" className="btn-ghost flex-1" onClick={onClose}>Cancel</button>
          <button type="submit" className="btn-volt flex-1 flex items-center justify-center gap-2" disabled={loading}>
            {loading ? <Loader2 size={14} className="animate-spin" /> : 'CONNECT'}
          </button>
        </div>
      </form>
    </Modal>
  )
}
