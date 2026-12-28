import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Sunrise, RefreshCw, Mail, ChevronDown, ChevronUp, Clock, CheckCircle2, Sparkles, ExternalLink,
} from 'lucide-react'
import { api } from '../lib/api'
import { useAuth } from '../context/AuthContext'
import { formatINR, formatPct } from '../lib/format'

interface Props {
  onSelectSymbol: (sym: string) => void
}

export const Briefing: React.FC<Props> = ({ onSelectSymbol }) => {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [brief, setBrief] = useState<any>(null)
  const [history, setHistory] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [expanded, setExpanded] = useState(true)
  const [emailEnabled, setEmailEnabled] = useState(true)
  const [briefTime, setBriefTime] = useState('08:30')
  const [toast, setToast] = useState('')
  const [busy, setBusy] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      const [today, hist] = await Promise.all([api.getTodayBriefing(), api.listBriefingHistory()])
      setBrief(today)
      setHistory(hist)
      if (today.schedule) {
        setEmailEnabled(today.schedule.daily_email_enabled)
        setBriefTime(today.schedule.briefing_time)
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [user])

  const regenerate = async () => {
    setBusy(true)
    setToast('')
    try {
      const fresh = await api.regenerateBriefing()
      setBrief((prev: any) => ({ ...fresh, schedule: prev?.schedule }))
      setToast('Briefing refreshed from your latest watchlist, portfolio & market data.')
      api.listBriefingHistory().then(setHistory)
    } finally {
      setBusy(false)
    }
  }

  const sendEmail = async () => {
    setBusy(true)
    setToast('')
    try {
      const res = await api.sendBriefingEmail()
      setToast(res.message)
      setBrief((b: any) => ({ ...b, email_sent: true, email_preview_url: res.preview_url }))
    } finally {
      setBusy(false)
    }
  }

  const savePrefs = async () => {
    await api.updateBriefingPrefs({ daily_email_enabled: emailEnabled, briefing_time: briefTime })
    setToast(`Daily Morning Brief scheduled for ${briefTime} IST.`)
  }

  const initials = (user?.full_name || 'SS').split(' ').map((x) => x[0]).join('').slice(0, 2).toUpperCase()
  const firstName = (user?.first_name || (user?.full_name || 'Investor').split(' ')[0])

  if (loading) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center text-slate-400 text-sm">
        Generating your personalized Morning Market Brief...
      </div>
    )
  }

  return (
    /* Editorial midnight-blue Morning Brief layout inspired by the uploaded reference image */
    <div className="relative rounded-3xl overflow-hidden border border-blue-900/50 shadow-2xl"
      style={{
        background: 'radial-gradient(circle at 80% 0%, rgba(29, 78, 216, 0.35) 0%, rgba(8, 17, 38, 0.98) 55%, #050a14 100%)',
      }}
    >
      <div className="p-6 sm:p-10 grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Main Editorial Brief Card */}
        <div className="lg:col-span-8 space-y-6">
          {/* Date Eyebrow + Greeting */}
          <div>
            <div className="flex items-center justify-between gap-3">
              <span className="text-[11px] font-semibold tracking-[0.18em] uppercase text-blue-300/80">
                {brief?.brief_date ? new Date(brief.brief_date + 'T00:00:00').toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' }) : 'TODAY'}
              </span>
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-blue-500/15 border border-blue-500/30 text-[10px] font-semibold text-blue-200">
                <Sparkles className="w-3 h-3" /> AI-Generated Personal Brief
              </span>
            </div>

            <h1 className="text-3xl sm:text-5xl font-bold text-white tracking-tight mt-2">
              {(brief?.greeting || 'Good morning').split(',')[0]},{' '}
              <span className="italic font-medium text-blue-200">{firstName}.</span>
            </h1>
            <p className="text-sm sm:text-base text-slate-300 mt-3 leading-relaxed max-w-2xl">
              {brief?.headline}
            </p>
          </div>

          {toast && (
            <div className="flex items-center gap-2 text-xs text-emerald-200 bg-emerald-500/15 border border-emerald-500/30 rounded-xl px-4 py-2.5">
              <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-400" />
              <span>{toast}</span>
            </div>
          )}

          {/* Collapsible Morning Brief Header + Market Summary Strip */}
          <div className="rounded-2xl bg-[#0b1528]/90 border border-slate-700/60 overflow-hidden">
            <button
              onClick={() => setExpanded(!expanded)}
              className="w-full px-5 py-4 flex items-center justify-between hover:bg-slate-800/30 transition"
            >
              <div className="flex items-center gap-3 text-left">
                <span className="w-2.5 h-2.5 rounded-full bg-blue-400 shadow-[0_0_10px_#60a5fa]" />
                <div>
                  <div className="text-sm font-bold text-white">Morning Brief</div>
                  <div className="text-[11px] text-slate-400">{brief?.brief_date} · Tailored for your watchlist &amp; portfolio</div>
                </div>
              </div>
              <div className="flex items-center gap-2.5">
                <span className="w-8 h-8 rounded-full bg-slate-800 border border-slate-600 flex items-center justify-center text-[11px] font-bold text-slate-200">
                  {initials}
                </span>
                {expanded ? <ChevronUp className="w-4 h-4 text-slate-400" /> : <ChevronDown className="w-4 h-4 text-slate-400" />}
              </div>
            </button>

            {expanded && (
              <div className="px-5 pb-5 border-t border-slate-800/70 pt-4">
                <div className="text-[10px] font-bold uppercase tracking-widest text-slate-400 mb-2.5">Market Summary</div>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  {(brief?.market_summary || []).map((m: any) => {
                    const up = (m.change_pct || 0) >= 0
                    return (
                      <button
                        key={m.symbol}
                        onClick={() => { onSelectSymbol(m.symbol); navigate('/') }}
                        className="rounded-xl bg-[#0f1d36] border border-slate-700/50 hover:border-blue-500/50 px-3.5 py-2.5 flex items-center justify-between transition"
                      >
                        <div className="text-left">
                          <div className="text-[10px] text-slate-400 font-semibold">{m.name}</div>
                          <div className="text-xs font-mono text-slate-200">{m.price?.toLocaleString('en-IN') ?? '—'}</div>
                        </div>
                        <span className={`font-mono text-xs font-bold ${up ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {formatPct(m.change_pct)}
                        </span>
                      </button>
                    )
                  })}
                </div>
              </div>
            )}
          </div>

          {/* CRITICAL / Needs Attention Section (Glowing orange left accent cards!) */}
          <div className="space-y-3">
            <div className="text-[11px] font-bold tracking-[0.18em] uppercase text-slate-400">
              Critical · Needs Attention
            </div>
            {(brief?.critical_items || []).map((item: any, idx: number) => (
              <div
                key={idx}
                className={`rounded-2xl bg-[#0b1528]/90 border border-slate-700/50 p-4 flex flex-wrap items-center justify-between gap-3 border-l-4 ${
                  item.severity === 'critical'
                    ? 'border-l-orange-500'
                    : item.severity === 'warning'
                    ? 'border-l-amber-400'
                    : 'border-l-blue-400'
                }`}
              >
                <div className="min-w-0 flex-1">
                  <div className="text-sm font-bold text-white">{item.title}</div>
                  <div className="text-xs text-slate-400 mt-0.5">{item.subtitle}</div>
                </div>
                <button
                  onClick={() => {
                    if (item.symbol) onSelectSymbol(item.symbol)
                    navigate(item.action_route || '/')
                  }}
                  className="px-4 py-1.5 rounded-full bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold transition shrink-0"
                >
                  {item.action_label}
                </button>
              </div>
            ))}
          </div>

          {/* Today's Research Priorities (Soft lime left accent!) */}
          <div className="space-y-3">
            <div className="text-[11px] font-bold tracking-[0.18em] uppercase text-slate-400">
              Priority · Today&apos;s Research Priorities
            </div>
            {(brief?.priorities || []).map((p: any) => (
              <button
                key={p.priority}
                onClick={() => navigate(p.route || '/')}
                className="w-full text-left rounded-2xl bg-[#0b1528]/85 border border-slate-700/50 hover:border-lime-400/40 p-4 border-l-4 border-l-lime-400 flex items-center gap-3.5 transition"
              >
                <span className="w-7 h-7 rounded-full bg-lime-400/15 border border-lime-400/30 text-lime-300 font-bold text-xs flex items-center justify-center shrink-0">
                  {p.priority}
                </span>
                <div>
                  <div className="text-sm font-semibold text-white">{p.title}</div>
                  <div className="text-xs text-slate-400 mt-0.5">{p.detail}</div>
                </div>
              </button>
            ))}
          </div>

          {/* Today's Research Highlights */}
          <div className="rounded-2xl bg-[#0b1528]/80 border border-slate-700/50 p-5 space-y-2.5">
            <div className="text-xs font-bold uppercase tracking-wider text-cyan-300 flex items-center gap-1.5">
              <Sunrise className="w-4 h-4" /> Today&apos;s Research Highlights
            </div>
            <ul className="space-y-2">
              {(brief?.highlights || []).map((h: any, i: number) => (
                <li key={i} className="text-xs sm:text-sm text-slate-200 flex items-start gap-2">
                  <span className="text-cyan-400 font-bold mt-0.5">•</span>
                  <span><strong className="text-white">{h.category}:</strong> {h.text}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Right Floating Widgets (Matching reference floating stats cards!) */}
        <aside className="lg:col-span-4 space-y-4">
          <div className="rounded-2xl bg-[#071122]/90 border border-slate-700/60 p-5 shadow-xl">
            <div className="text-xs text-slate-400">Your Portfolio Value</div>
            <div className="text-3xl font-extrabold font-mono text-white mt-1">
              {formatINR(brief?.portfolio_value)}
            </div>
            <div className={`text-xs font-mono font-semibold mt-1 ${(brief?.portfolio_pnl_pct || 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
              {formatPct(brief?.portfolio_pnl_pct)} Unrealized
            </div>
          </div>

          <div className="rounded-2xl bg-[#071122]/90 border border-slate-700/60 p-5 shadow-xl">
            <div className="text-xs text-slate-400">Attention Queue</div>
            <div className="text-3xl font-extrabold font-mono text-white mt-1">
              {brief?.attention_count ?? 0}
            </div>
            <div className="text-xs font-semibold text-orange-400 mt-1">
              {brief?.attention_count ? `${brief.attention_count} item(s) need attention` : 'All clear today'}
            </div>
          </div>

          {/* Actions & Email Scheduler Card */}
          <div className="rounded-2xl bg-[#071122]/90 border border-slate-700/60 p-5 space-y-3">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center gap-1.5">
              <Mail className="w-3.5 h-3.5 text-blue-400" /> Delivery &amp; Schedule
            </h3>

            <button
              onClick={regenerate}
              disabled={busy}
              className="w-full py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-white flex items-center justify-center gap-2 transition disabled:opacity-60"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${busy ? 'animate-spin' : ''}`} /> Regenerate Today&apos;s Brief
            </button>
            <button
              onClick={sendEmail}
              disabled={busy}
              className="w-full py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-xs font-semibold text-white flex items-center justify-center gap-2 transition disabled:opacity-60"
            >
              <Mail className="w-3.5 h-3.5" /> Send / Generate Email Brief
            </button>

            {brief?.email_preview_url && (
              <a
                href={brief.email_preview_url}
                target="_blank"
                rel="noreferrer"
                className="w-full py-2 rounded-xl border border-cyan-500/40 text-cyan-300 hover:bg-cyan-500/10 text-xs font-semibold flex items-center justify-center gap-1.5 transition"
              >
                <ExternalLink className="w-3.5 h-3.5" /> Open HTML Email Preview
              </a>
            )}

            <div className="pt-3 border-t border-slate-800 space-y-2.5">
              <label className="flex items-center justify-between text-xs text-slate-200 cursor-pointer">
                <span>Daily morning background job</span>
                <input
                  type="checkbox"
                  checked={emailEnabled}
                  onChange={(e) => setEmailEnabled(e.target.checked)}
                  className="accent-blue-500 w-4 h-4"
                />
              </label>
              <div className="flex items-center justify-between gap-2 text-xs text-slate-300">
                <span className="flex items-center gap-1"><Clock className="w-3.5 h-3.5 text-slate-400" /> Time (IST)</span>
                <input
                  type="time"
                  value={briefTime}
                  onChange={(e) => setBriefTime(e.target.value)}
                  className="px-2.5 py-1 rounded bg-slate-900 border border-slate-700 text-xs font-mono text-white"
                />
              </div>
              <button
                onClick={savePrefs}
                className="w-full py-1.5 rounded-lg bg-emerald-600/20 border border-emerald-500/40 text-emerald-300 hover:bg-emerald-600/30 text-xs font-semibold"
              >
                Save Schedule
              </button>
            </div>
          </div>

          {/* Archive */}
          <div className="rounded-2xl bg-[#071122]/90 border border-slate-700/60 p-4 space-y-2">
            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400">Brief Archive</div>
            {history.map((h) => (
              <button
                key={h.id}
                onClick={() => setBrief((prev: any) => ({ ...h, schedule: prev?.schedule }))}
                className="w-full text-left px-3 py-2 rounded-lg bg-slate-900/70 hover:bg-slate-800 border border-slate-800 flex items-center justify-between text-xs"
              >
                <span className="font-mono text-slate-200">{h.brief_date}</span>
                <span className="text-[10px] text-blue-300">{h.attention_count} alert(s)</span>
              </button>
            ))}
          </div>
        </aside>
      </div>
    </div>
  )
}
