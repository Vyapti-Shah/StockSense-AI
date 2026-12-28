import React, { useState, useEffect, useRef } from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import {
  Activity, BarChart3, Newspaper, BrainCircuit, MessageSquareCode,
  GitCompareArrows, Briefcase, FileText, Filter, Search, TrendingUp, LayoutDashboard, Sunrise, Scale, Sparkles, Bell, CheckCheck, Trash2,
} from 'lucide-react'
import { api } from '../lib/api'
import { formatINR, formatPct, timeAgo } from '../lib/format'
import { AuthUser } from '../lib/types'

interface Props {
  children: React.ReactNode
  selectedSymbol: string
  onSelectSymbol: (sym: string) => void
  tickerTape: { symbol: string; short: string; price: number | null; change_pct: number | null }[]
  user: (AuthUser & { avatar_url?: string }) | null
}

const NAV_ITEMS = [
  { to: '/', label: 'Market', icon: Activity },
  { to: '/dashboard', label: 'My Hub', icon: LayoutDashboard },
  { to: '/briefing', label: 'Brief', icon: Sunrise },
  { to: '/analysis', label: 'Analysis', icon: BarChart3 },
  { to: '/news', label: 'News AI', icon: Newspaper },
  { to: '/forecast', label: 'Forecast', icon: BrainCircuit },
  { to: '/copilot', label: 'Copilot', icon: Sparkles },
  { to: '/chat', label: 'FinAI', icon: MessageSquareCode },
  { to: '/debate', label: 'Debate', icon: Scale },
  { to: '/compare', label: 'Compare', icon: GitCompareArrows },
  { to: '/portfolio', label: 'Portfolio', icon: Briefcase },
  { to: '/alerts', label: 'Alerts', icon: Bell },
  { to: '/reports', label: 'Reports', icon: FileText },
  { to: '/screener', label: 'Screener', icon: Filter },
]

export const Layout: React.FC<Props> = ({
  children, selectedSymbol, onSelectSymbol, tickerTape, user,
}) => {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState<any[]>([])
  const [open, setOpen] = useState(false)
  const [bellOpen, setBellOpen] = useState(false)
  const [notifs, setNotifs] = useState<{ unread_count: number; items: any[] }>({ unread_count: 0, items: [] })
  const searchRef = useRef<HTMLDivElement>(null)
  const bellRef = useRef<HTMLDivElement>(null)
  const navigate = useNavigate()

  const loadNotifs = () => {
    if (!user) return
    api.getAlertNotifications().then(setNotifs).catch(() => {})
  }

  useEffect(() => {
    loadNotifs()
    if (!user) return
    const id = setInterval(loadNotifs, 45000)
    return () => clearInterval(id)
  }, [user])

  useEffect(() => {
    const t = setTimeout(async () => {
      if (query.trim().length >= 1) {
        try {
          const r = await api.searchStocks(query.trim())
          setResults(r.slice(0, 8))
        } catch {
          setResults([])
        }
      } else {
        setResults([])
      }
    }, 180)
    return () => clearTimeout(t)
  }, [query])

  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (searchRef.current && !searchRef.current.contains(e.target as Node)) setOpen(false)
      if (bellRef.current && !bellRef.current.contains(e.target as Node)) setBellOpen(false)
    }
    document.addEventListener('mousedown', onClick)
    return () => document.removeEventListener('mousedown', onClick)
  }, [])

  const pickStock = (sym: string) => {
    onSelectSymbol(sym)
    setQuery('')
    setOpen(false)
    if (window.location.pathname === '/screener') navigate('/')
  }

  return (
    <div className="min-h-screen flex flex-col bg-[#080c14] text-slate-100">
      {/* Top Quantive-style Navigation Bar */}
      <header className="no-print sticky top-0 z-50 border-b border-slate-800/80 bg-[#0a0f1c]/95 backdrop-blur-md">
        <div className="max-w-[1680px] mx-auto px-3 h-14 flex items-center justify-between gap-2">
          {/* Brand */}
          <NavLink to="/" className="flex items-center gap-2 shrink-0">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500 to-cyan-400 flex items-center justify-center shadow-lg shadow-blue-500/20">
              <TrendingUp className="w-4 h-4 text-white" />
            </div>
            <div className="leading-tight hidden sm:block">
              <div className="font-bold text-sm tracking-tight text-white">StockSense <span className="text-cyan-400">AI</span></div>
              <div className="text-[9px] text-slate-400 uppercase tracking-wider">NSE Research Terminal</div>
            </div>
          </NavLink>

          {/* Pill Navigation */}
          <nav className="hidden 2xl:flex items-center justify-center gap-0.5 flex-1 min-w-0 px-1">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/'}
                  className={({ isActive }) =>
                    `flex items-center gap-1 px-2 py-1.5 rounded-full text-[11px] font-medium transition-all whitespace-nowrap shrink-0 ${
                      isActive
                        ? 'bg-blue-600 text-white shadow-sm shadow-blue-600/40'
                        : 'text-slate-400 hover:text-slate-100 hover:bg-slate-800/70'
                    }`
                  }
                >
                  <Icon className="w-3.5 h-3.5 shrink-0" />
                  {item.label}
                </NavLink>
              )
            })}
          </nav>

          {/* Global Stock Search + Account */}
          <div className="flex items-center gap-2 shrink-0">
            <div ref={searchRef} className="relative w-40 sm:w-48 xl:w-52">
              <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                value={query}
                onFocus={() => setOpen(true)}
                onChange={(e) => { setQuery(e.target.value); setOpen(true) }}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' && query.trim()) {
                    e.preventDefault()
                    if (results.length > 0) pickStock(results[0].symbol)
                    else pickStock(query.trim().toUpperCase())
                  }
                }}
                placeholder={`Search (${selectedSymbol.replace('.NS', '')})`}
                className="w-full pl-8 pr-2.5 py-1.5 text-xs rounded-full bg-slate-900 border border-slate-700/80 text-slate-100 placeholder-slate-500 focus:outline-none focus:border-blue-500"
              />
              {open && results.length > 0 && (
                <div className="absolute right-0 mt-1.5 w-80 rounded-xl border border-slate-700 bg-[#0d1321] shadow-2xl overflow-hidden z-50">
                  {results.map((r) => (
                    <button
                      key={r.symbol}
                      onClick={() => pickStock(r.symbol)}
                      className="w-full px-3 py-2 flex items-center justify-between hover:bg-slate-800/80 text-left border-b border-slate-800/60 last:border-0"
                    >
                      <div>
                        <div className="text-xs font-semibold text-white">{r.short_symbol} <span className="text-[10px] font-normal text-slate-400">· {r.sector}</span></div>
                        <div className="text-[11px] text-slate-400 truncate max-w-[175px]">{r.name}</div>
                      </div>
                      <div className="text-right font-mono">
                        <div className="text-xs text-slate-100">{formatINR(r.last_price)}</div>
                        <div className={`text-[10px] ${(r.day_change_pct || 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                          {formatPct(r.day_change_pct)}
                        </div>
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </div>

            {/* StockPulse-style Notification Bell Popup */}
            {user && (
              <div ref={bellRef} className="relative">
                <button
                  onClick={() => { setBellOpen(!bellOpen); if (!bellOpen) loadNotifs() }}
                  className="relative p-2 rounded-full bg-slate-900 border border-slate-700/80 text-slate-300 hover:text-white hover:border-slate-500 transition"
                  title="Smart Price & News Alerts"
                >
                  <Bell className="w-3.5 h-3.5" />
                  {notifs.unread_count > 0 && (
                    <span className="absolute -top-1 -right-1 min-w-[16px] h-4 px-1 rounded-full bg-rose-500 text-white text-[9px] font-bold flex items-center justify-center">
                      {notifs.unread_count}
                    </span>
                  )}
                </button>
                {bellOpen && (
                  <div className="absolute right-0 mt-2 w-80 rounded-2xl border border-slate-700 bg-[#0b0f13] shadow-2xl overflow-hidden z-50">
                    <div className="px-3.5 py-2.5 border-b border-slate-800 flex items-center justify-between">
                      <div className="flex items-center gap-1.5">
                        <Bell className="w-3.5 h-3.5 text-slate-200" />
                        <span className="text-xs font-bold text-white">Price &amp; News Alerts</span>
                        {notifs.unread_count > 0 && (
                          <span className="px-1.5 py-0.5 rounded-full bg-rose-500/20 text-rose-300 text-[9px] font-bold">
                            {notifs.unread_count} new
                          </span>
                        )}
                      </div>
                      <div className="flex items-center gap-2 text-[10px]">
                        <button onClick={async () => { await api.markAllAlertsRead(); loadNotifs() }} className="text-slate-300 hover:text-white" title="Mark all read">
                          <CheckCheck className="w-3.5 h-3.5" />
                        </button>
                        <button onClick={async () => { await api.clearAlertNotifications(); loadNotifs() }} className="text-rose-400 hover:text-rose-300" title="Clear all">
                          <Trash2 className="w-3 h-3" />
                        </button>
                      </div>
                    </div>
                    <div className="max-h-72 overflow-y-auto p-2 space-y-1.5">
                      {notifs.items.slice(0, 6).map((n) => (
                        <button
                          key={n.id}
                          onClick={() => { pickStock(n.symbol); setBellOpen(false) }}
                          className={`w-full text-left rounded-xl p-2.5 border transition ${
                            n.severity === 'bearish'
                              ? 'bg-rose-500/5 border-rose-500/30'
                              : n.severity === 'bullish'
                              ? 'bg-emerald-500/5 border-emerald-500/30'
                              : 'bg-slate-900 border-slate-800'
                          }`}
                        >
                          <div className="flex justify-between items-center text-[11px]">
                            <span className="font-bold text-white">{n.short_symbol} {!n.is_read && <span className="inline-block w-1.5 h-1.5 rounded-full bg-emerald-400 ml-1" />}</span>
                            <span className="font-mono text-[10px] text-emerald-400">{n.metric_badge}</span>
                          </div>
                          <div className="text-[10.5px] text-slate-300 truncate mt-0.5">{n.title}</div>
                          <div className="text-[9px] text-slate-500 mt-1">{timeAgo(n.triggered_at)}</div>
                        </button>
                      ))}
                      {!notifs.items.length && (
                        <div className="text-[11px] text-slate-500 py-5 text-center">All quiet — no triggered alerts.</div>
                      )}
                    </div>
                    <button
                      onClick={() => { setBellOpen(false); navigate('/alerts') }}
                      className="w-full py-2 border-t border-slate-800 text-[11px] font-semibold text-emerald-400 hover:bg-slate-900 transition"
                    >
                      Manage All Alert Rules →
                    </button>
                  </div>
                )}
              </div>
            )}

            {user ? (
              <NavLink
                to="/profile"
                className="flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 hover:bg-emerald-500/20 text-emerald-300 text-xs font-medium transition"
              >
                {user.avatar_url ? (
                  <img src={user.avatar_url} alt="" className="w-5 h-5 rounded-full object-cover" />
                ) : (
                  <span className="w-5 h-5 rounded-full bg-emerald-500/25 flex items-center justify-center text-[10px] font-bold">
                    {user.full_name.slice(0, 1).toUpperCase()}
                  </span>
                )}
                <span className="hidden sm:inline">{user.full_name.split(' ')[0]}</span>
              </NavLink>
            ) : (
              <div className="flex items-center gap-1.5">
                <NavLink
                  to="/login"
                  className="px-2.5 py-1.5 rounded-full border border-emerald-500/40 text-emerald-300 hover:bg-emerald-500/10 text-[11px] font-semibold transition"
                >
                  Log in
                </NavLink>
                <NavLink
                  to="/signup"
                  className="hidden sm:inline-flex px-2.5 py-1.5 rounded-full bg-blue-600 hover:bg-blue-500 text-white text-[11px] font-semibold transition"
                >
                  Sign up
                </NavLink>
              </div>
            )}
          </div>
        </div>

        {/* Compact nav row for <= 2xl screens (never clips or overlaps logo/search) */}
        <div className="2xl:hidden flex flex-wrap items-center justify-center gap-1 px-3 py-1.5 border-t border-slate-800/60">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/'}
                className={({ isActive }) =>
                  `flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium whitespace-nowrap ${
                    isActive ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'
                  }`
                }
              >
                <Icon className="w-3 h-3" />
                {item.label}
              </NavLink>
            )
          })}
        </div>

        {/* Live Scrolling Ticker Tape Marquee (Image 1 style) */}
        {tickerTape.length > 0 && (
          <div className="border-t border-slate-800/60 bg-[#060911] overflow-hidden h-8 flex items-center">
            <div className="animate-marquee flex items-center gap-6 px-4">
              {[...tickerTape, ...tickerTape].map((t, i) => {
                const pos = (t.change_pct || 0) >= 0
                return (
                  <button
                    key={`${t.symbol}-${i}`}
                    onClick={() => pickStock(t.symbol)}
                    className="flex items-center gap-2 text-[11px] hover:opacity-80 transition shrink-0"
                  >
                    <span className="font-bold text-slate-200">{t.short}</span>
                    <span className="font-mono text-slate-400">{formatINR(t.price)}</span>
                    <span className={`font-mono font-semibold ${pos ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {formatPct(t.change_pct)}
                    </span>
                  </button>
                )
              })}
            </div>
          </div>
        )}
      </header>

      {/* Main Content */}
      <main className="flex-1 max-w-[1680px] w-full mx-auto px-4 py-4">
        {children}
      </main>

      {/* Footer */}
      <footer className="no-print border-t border-slate-800/70 py-3 px-4 text-center text-[11px] text-slate-500">
        StockSense AI — Powered by FastAPI, React, TradingView Lightweight Charts, Qdrant RAG, FinBERT &amp; Scikit-Learn / XGBoost / LightGBM.
        <span className="ml-2 text-slate-400">Educational research only — not SEBI investment advice.</span>
      </footer>
    </div>
  )
}
