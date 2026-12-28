import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Bell, Plus, Trash2, Sparkles, RefreshCw, CheckCheck, CheckCircle2, Circle, Radio,
} from 'lucide-react'
import { api } from '../lib/api'
import { useAuth } from '../context/AuthContext'
import { formatINR, timeAgo } from '../lib/format'

interface Props {
  overview: any
  onSelectSymbol: (sym: string) => void
}

const CONDITION_OPTIONS = [
  { value: 'PRICE_ABOVE', label: 'Price crosses above (₹)', defaultThreshold: 3000 },
  { value: 'PRICE_BELOW', label: 'Price drops below (₹)', defaultThreshold: 3000 },
  { value: 'RSI_ABOVE', label: 'RSI(14) crosses above', defaultThreshold: 70 },
  { value: 'RSI_BELOW', label: 'RSI(14) drops below', defaultThreshold: 35 },
  { value: 'VOLUME_SPIKE', label: 'Volume ≥ Nx 20D avg', defaultThreshold: 1.5 },
  { value: 'IMPORTANT_NEWS', label: 'New important company news', defaultThreshold: 1 },
  { value: 'EARNINGS_ANNOUNCED', label: 'Financial results announced', defaultThreshold: 1 },
  { value: 'SENTIMENT_NEGATIVE', label: 'Negative news sentiment active', defaultThreshold: 1 },
  { value: 'SENTIMENT_POSITIVE', label: 'Positive news sentiment active', defaultThreshold: 1 },
  { value: 'SENTIMENT_SHIFT', label: 'News sentiment shift (±score)', defaultThreshold: 0.2 },
]

const NL_EXAMPLES = [
  'If TCS falls below ₹3,000 and negative news sentiment increases, notify me.',
  'Notify me if RELIANCE RSI drops below 35 or volume spikes 1.5x.',
  'Alert if HDFCBANK announces financial results and positive sentiment rises.',
]

export const Alerts: React.FC<Props> = ({ overview, onSelectSymbol }) => {
  const { user } = useAuth()
  const navigate = useNavigate()
  const stocks = overview?.stocks || []

  const [rules, setRules] = useState<any[]>([])
  const [notifs, setNotifs] = useState<{ unread_count: number; items: any[] }>({ unread_count: 0, items: [] })
  const [scanning, setScanning] = useState(false)
  const [lastScan, setLastScan] = useState('')
  const [toast, setToast] = useState('')

  // NL Rule Builder
  const [nlText, setNlText] = useState(NL_EXAMPLES[0])

  // Visual Compound Builder
  const [symbol, setSymbol] = useState('TCS.NS')
  const [logicOp, setLogicOp] = useState<'AND' | 'OR'>('AND')
  const [message, setMessage] = useState('')
  const [conditions, setConditions] = useState<{ type: string; threshold: number }[]>([
    { type: 'PRICE_BELOW', threshold: 3000 },
    { type: 'SENTIMENT_NEGATIVE', threshold: 1 },
  ])

  const load = async () => {
    const [r, n] = await Promise.all([api.listAlertRules(), api.getAlertNotifications()])
    setRules(r)
    setNotifs(n)
  }

  useEffect(() => {
    load().catch(() => {})
  }, [user])

  const parseNL = async (txt = nlText) => {
    const res = await api.parseNlAlert(txt, symbol)
    setSymbol(res.symbol)
    setLogicOp(res.logic_op)
    setConditions(res.conditions)
    setMessage(res.message)
    setToast(`Parsed ${res.conditions.length} ${res.logic_op} condition(s) for ${res.short_symbol}. Review & click Create Smart Alert.`)
  }

  const createRule = async (e: React.FormEvent) => {
    e.preventDefault()
    setToast('')
    const res = await api.createAlertRule({ symbol, logic_op: logicOp, conditions, message })
    setMessage('')
    await load()
    setToast(
      res.newly_triggered
        ? `Alert created & IMMEDIATELY TRIGGERED for ${res.short_symbol}! Check the notification bell.`
        : `Smart alert rule created for ${res.short_symbol}. Monitoring live every 60s.`
    )
  }

  const scanNow = async () => {
    setScanning(true)
    setToast('')
    try {
      const res = await api.scanAlerts()
      setLastScan(new Date().toLocaleTimeString())
      setRules(res.rules || [])
      const n = await api.getAlertNotifications()
      setNotifs(n)
      setToast(`Scanned ${res.scanned} active rule(s) · ${res.newly_triggered} new notification(s) triggered.`)
    } finally {
      setScanning(false)
    }
  }

  return (
    <div className="space-y-4">
      {/* StockPulse-style Market Scanner Header */}
      <div className="ss-card p-4 flex flex-wrap items-center justify-between gap-4 border-emerald-500/20">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-violet-500/15 border border-violet-500/35 flex items-center justify-center">
            <Radio className="w-5 h-5 text-violet-300" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-base font-bold text-white">Smart Price &amp; News Alert Scanner</h1>
              <span className="px-2 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-[10px] font-semibold">
                ● Live Monitor
              </span>
            </div>
            <p className="text-xs text-slate-400">
              Monitoring {stocks.length || 24} NSE stocks &amp; news feeds every 60s {lastScan ? `· Last scan ${lastScan}` : ''}
            </p>
          </div>
        </div>
        <button
          onClick={scanNow}
          disabled={scanning}
          className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold flex items-center gap-2 transition disabled:opacity-60"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${scanning ? 'animate-spin' : ''}`} />
          Scan All Rules Now
        </button>
      </div>

      {toast && (
        <div className="text-xs text-emerald-300 bg-emerald-500/10 border border-emerald-500/30 rounded-xl px-4 py-2.5 flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4 shrink-0" /> {toast}
        </div>
      )}

      {/* Natural Language Compound Rule Parser */}
      <div className="ss-card p-5 space-y-3">
        <div className="text-xs font-bold uppercase tracking-wider text-violet-300 flex items-center gap-1.5">
          <Sparkles className="w-3.5 h-3.5" /> Natural Language Alert Builder
        </div>
        <div className="flex flex-wrap gap-2">
          <input
            value={nlText}
            onChange={(e) => setNlText(e.target.value)}
            placeholder="If TCS falls below ₹3,000 and negative news sentiment increases, notify me."
            className="flex-1 min-w-[260px] px-3.5 py-2.5 rounded-lg bg-slate-950 border border-slate-700 text-xs text-white focus:outline-none focus:border-violet-500"
          />
          <button
            type="button"
            onClick={() => parseNL()}
            className="px-4 py-2.5 rounded-lg bg-violet-600 hover:bg-violet-500 text-white text-xs font-semibold flex items-center gap-1.5"
          >
            <Sparkles className="w-3.5 h-3.5" /> Parse into Rule
          </button>
        </div>
        <div className="flex flex-wrap gap-2">
          {NL_EXAMPLES.map((ex) => (
            <button
              key={ex}
              onClick={() => { setNlText(ex); parseNL(ex) }}
              className="px-2.5 py-1 rounded-full bg-slate-900 border border-slate-800 hover:border-violet-500/50 text-[10px] text-slate-300"
            >
              {ex}
            </button>
          ))}
        </div>

        {/* Visual Multi-Condition AND / OR Builder */}
        <form onSubmit={createRule} className="pt-3 border-t border-slate-800 space-y-3">
          <div className="flex flex-wrap items-center gap-3">
            <select
              value={symbol}
              onChange={(e) => setSymbol(e.target.value)}
              className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs font-semibold text-white"
            >
              {stocks.map((s: any) => (
                <option key={s.symbol} value={s.symbol}>{s.short_symbol} — {formatINR(s.last_price)}</option>
              ))}
            </select>
            <div className="flex items-center bg-slate-900 border border-slate-700 rounded-lg p-0.5 text-xs font-bold">
              {(['AND', 'OR'] as const).map((op) => (
                <button
                  key={op}
                  type="button"
                  onClick={() => setLogicOp(op)}
                  className={`px-3 py-1 rounded-md transition ${logicOp === op ? 'bg-emerald-600 text-white' : 'text-slate-400'}`}
                >
                  {op}
                </button>
              ))}
            </div>
            <input
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              placeholder="Custom alert label (optional)"
              className="flex-1 min-w-[180px] px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white"
            />
          </div>

          <div className="space-y-2">
            {conditions.map((c, idx) => (
              <div key={idx} className="flex flex-wrap items-center gap-2">
                {idx > 0 && (
                  <span className="px-2 py-0.5 rounded bg-slate-800 text-[10px] font-bold text-emerald-400">{logicOp}</span>
                )}
                <select
                  value={c.type}
                  onChange={(e) => {
                    const opt = CONDITION_OPTIONS.find((o) => o.value === e.target.value)
                    setConditions((prev) => prev.map((it, i) => (i === idx ? { type: e.target.value, threshold: opt?.defaultThreshold ?? 1 } : it)))
                  }}
                  className="flex-1 min-w-[210px] px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs text-white"
                >
                  {CONDITION_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
                </select>
                <input
                  type="number"
                  step="0.05"
                  value={c.threshold}
                  onChange={(e) => setConditions((prev) => prev.map((it, i) => (i === idx ? { ...it, threshold: Number(e.target.value) } : it)))}
                  className="w-28 px-3 py-2 rounded-lg bg-slate-950 border border-slate-700 text-xs font-mono text-white"
                />
                {conditions.length > 1 && (
                  <button
                    type="button"
                    onClick={() => setConditions((prev) => prev.filter((_, i) => i !== idx))}
                    className="p-2 text-slate-500 hover:text-rose-400"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {conditions.length < 5 && (
              <button
                type="button"
                onClick={() => setConditions((prev) => [...prev, { type: 'VOLUME_SPIKE', threshold: 1.5 }])}
                className="px-3 py-1.5 rounded-lg border border-slate-700 hover:border-cyan-500 text-xs text-slate-300 flex items-center gap-1"
              >
                <Plus className="w-3.5 h-3.5" /> Add Condition
              </button>
            )}
            <button
              type="submit"
              className="px-5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold flex items-center gap-1.5"
            >
              <Bell className="w-3.5 h-3.5" /> Create Smart Alert
            </button>
          </div>
        </form>
      </div>

      {/* Main Split: Active Rules + Triggered Notification Feed (StockPulse card style!) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-7 ss-card p-4 space-y-3">
          <h3 className="text-sm font-bold text-white">Active Smart Alert Rules ({rules.length})</h3>
          {rules.map((r) => (
            <div key={r.id} className="rounded-xl bg-slate-950/75 border border-slate-800 p-3.5 space-y-2">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-bold text-white text-sm">{r.short_symbol}</span>
                    <span className="text-xs font-mono text-slate-400">{formatINR(r.current_price)}</span>
                    <span className="px-1.5 py-0.5 rounded bg-slate-800 text-[10px] font-bold text-cyan-300">{r.logic_op}</span>
                    {r.triggered ? (
                      <span className="px-2 py-0.5 rounded-full bg-rose-500/20 border border-rose-500/40 text-rose-300 text-[10px] font-bold">
                        ● TRIGGERED
                      </span>
                    ) : (
                      <span className="px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 text-[10px] font-semibold">
                        Monitoring
                      </span>
                    )}
                  </div>
                  <div className="text-xs text-slate-300 mt-0.5">{r.message}</div>
                </div>
                <button
                  onClick={async () => { await api.deleteAlertRule(r.id); load() }}
                  className="text-slate-500 hover:text-rose-400 p-1"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {(r.evaluation || []).map((ev: any, i: number) => (
                  <div
                    key={i}
                    className={`px-2.5 py-1 rounded-lg border text-[10.5px] flex items-center gap-1.5 ${
                      ev.matched
                        ? 'bg-emerald-500/10 border-emerald-500/35 text-emerald-300'
                        : 'bg-slate-900 border-slate-800 text-slate-400'
                    }`}
                  >
                    {ev.matched ? <CheckCircle2 className="w-3 h-3" /> : <Circle className="w-3 h-3" />}
                    <span>{ev.type}: <strong className="font-mono">{ev.observed}</strong></span>
                  </div>
                ))}
              </div>
            </div>
          ))}
          {!rules.length && <div className="text-xs text-slate-500 py-6 text-center">No alert rules yet. Create one above!</div>}
        </div>

        {/* StockPulse-style Triggered Notifications Drawer Card */}
        <aside className="lg:col-span-5 ss-card p-4 space-y-3">
          <div className="flex items-center justify-between border-b border-slate-800 pb-2.5">
            <div className="flex items-center gap-2">
              <Bell className="w-4 h-4 text-slate-200" />
              <span className="text-sm font-bold text-white">Price &amp; News Alerts</span>
              <span className="px-2 py-0.5 rounded-full bg-rose-500/20 text-rose-300 text-[10px] font-bold">
                {notifs.unread_count} new
              </span>
            </div>
            <div className="flex items-center gap-2 text-[11px]">
              <button onClick={async () => { await api.markAllAlertsRead(); load() }} className="text-slate-300 hover:text-white flex items-center gap-1">
                <CheckCheck className="w-3.5 h-3.5" /> Read all
              </button>
              <button onClick={async () => { await api.clearAlertNotifications(); load() }} className="text-rose-400 hover:text-rose-300 flex items-center gap-1">
                <Trash2 className="w-3 h-3" /> Clear
              </button>
            </div>
          </div>

          <div className="space-y-2 max-h-[480px] overflow-y-auto pr-0.5">
            {notifs.items.map((n) => (
              <button
                key={n.id}
                onClick={() => { onSelectSymbol(n.symbol); navigate('/') }}
                className={`w-full text-left rounded-xl p-3 border transition ${
                  n.severity === 'bullish'
                    ? 'bg-emerald-500/5 border-emerald-500/30 hover:border-emerald-400/60'
                    : n.severity === 'bearish'
                    ? 'bg-rose-500/5 border-rose-500/30 hover:border-rose-400/60'
                    : 'bg-slate-900/70 border-slate-700/70 hover:border-cyan-500/50'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-bold text-white flex items-center gap-1.5">
                    {n.short_symbol}
                    {!n.is_read && <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />}
                  </span>
                  <span className={`font-mono text-[10.5px] font-semibold ${n.severity === 'bearish' ? 'text-rose-400' : 'text-emerald-400'}`}>
                    {n.metric_badge}
                  </span>
                </div>
                <div className="text-[11px] text-slate-200 mt-1">{n.title}</div>
                <div className="text-[10px] text-slate-400 mt-0.5 line-clamp-2">{n.summary}</div>
                <div className="text-[9.5px] text-slate-500 mt-1.5">{timeAgo(n.triggered_at)}</div>
              </button>
            ))}
            {!notifs.items.length && (
              <div className="text-xs text-slate-500 py-8 text-center">No triggered notifications yet.</div>
            )}
          </div>
        </aside>
      </div>
    </div>
  )
}
