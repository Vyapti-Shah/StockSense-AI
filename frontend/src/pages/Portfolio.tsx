import React, { useEffect, useState } from 'react'
import {
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid, PieChart, Pie, Cell,
} from 'recharts'
import {
  Briefcase, Plus, Trash2, Bell, ShieldAlert, TrendingUp, LogOut, Sparkles, Star,
} from 'lucide-react'
import { api, setToken } from '../lib/api'
import { AuthUser } from '../lib/types'
import { formatINR, formatPct } from '../lib/format'
import { Sparkline } from '../components/Sparkline'

interface Props {
  user: AuthUser | null
  onAuthChange: (u: AuthUser | null) => void
  onSelectSymbol: (sym: string) => void
  overview: any
}

const PIE_COLORS = ['#10b981', '#3b82f6', '#8b5cf6', '#f59e0b', '#06b6d4', '#f43f5e']

export const Portfolio: React.FC<Props> = ({ user, onAuthChange, onSelectSymbol, overview }) => {
  const [portfolio, setPortfolio] = useState<any>(null)
  const [watchlist, setWatchlist] = useState<any>(null)
  const [alerts, setAlerts] = useState<any[]>([])
  const [events, setEvents] = useState<any[]>([])

  // Auth form
  const [authMode, setAuthMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('demo@stocksense.ai')
  const [password, setPassword] = useState('StockSense@2026')
  const [fullName, setFullName] = useState('')
  const [authErr, setAuthErr] = useState('')

  // Add holding / alert / watchlist forms
  const [hSym, setHSym] = useState('RELIANCE.NS')
  const [hQty, setHQty] = useState('10')
  const [hPrice, setHPrice] = useState('1200')
  const [hDate, setHDate] = useState('2026-06-01')
  const [aSym, setASym] = useState('TCS.NS')
  const [aType, setAType] = useState('PRICE_ABOVE')
  const [aVal, setAVal] = useState('4500')
  const [wSym, setWSym] = useState('MARUTI.NS')

  const stocks = overview?.stocks || []

  const loadAll = async () => {
    if (!user) return
    const [p, w, a, ev] = await Promise.all([
      api.getPortfolio(),
      api.getWatchlist(),
      api.getAlerts(),
      api.getEvents(),
    ])
    setPortfolio(p)
    setWatchlist(w)
    setAlerts(a)
    setEvents(ev)
  }

  useEffect(() => {
    loadAll().catch(() => {})
  }, [user])

  const handleAuth = async (e: React.FormEvent) => {
    e.preventDefault()
    setAuthErr('')
    try {
      const res = authMode === 'login' ? await api.login(email, password) : await api.register(email, fullName, password)
      setToken(res.access_token)
      onAuthChange(res.user)
    } catch (err: any) {
      setAuthErr(err.message)
    }
  }

  const handleDemo = async () => {
    setAuthErr('')
    try {
      const res = await api.demoLogin()
      setToken(res.access_token)
      onAuthChange(res.user)
    } catch (err: any) {
      setAuthErr(err.message)
    }
  }

  if (!user) {
    return (
      <div className="max-w-md mx-auto mt-10 ss-card p-6 space-y-4">
        <div className="text-center">
          <div className="w-12 h-12 rounded-2xl bg-emerald-500/20 border border-emerald-500/30 flex items-center justify-center mx-auto mb-3">
            <Briefcase className="w-6 h-6 text-emerald-400" />
          </div>
          <h1 className="text-xl font-bold text-white">FinSight Portfolio &amp; Watchlist</h1>
          <p className="text-xs text-slate-400 mt-1">Sign in to track holdings, risk analytics, watchlists, and smart AI alerts.</p>
        </div>
        <button onClick={handleDemo} className="w-full py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-sm font-semibold transition">
          One-Click Demo Sign In (Arjun Mehta)
        </button>
        <div className="text-center text-[11px] text-slate-500">OR USE ACCOUNT</div>
        <form onSubmit={handleAuth} className="space-y-3">
          {authMode === 'register' && (
            <input value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Full Name" className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white" />
          )}
          <input value={email} onChange={(e) => setEmail(e.target.value)} placeholder="Email" className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white" />
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password" className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white" />
          {authErr && <div className="text-xs text-rose-400">{authErr}</div>}
          <button type="submit" className="w-full py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold">
            {authMode === 'login' ? 'Sign In' : 'Create Account'}
          </button>
        </form>
        <button onClick={() => setAuthMode(authMode === 'login' ? 'register' : 'login')} className="w-full text-xs text-cyan-400 hover:underline">
          {authMode === 'login' ? 'Need an account? Register' : 'Already have an account? Sign In'}
        </button>
      </div>
    )
  }

  const rm = portfolio?.risk_metrics || {}

  return (
    <div className="space-y-4">
      {/* FinSight Header (Image 8!) */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-bold text-white">Portfolio Overview</h1>
          <p className="text-xs text-slate-400">Welcome back, {user.full_name}! Here&apos;s your NSE equity exposure, risk diagnostics &amp; smart alerts.</p>
        </div>
        <button
          onClick={() => { setToken(null); onAuthChange(null) }}
          className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-300 flex items-center gap-1.5"
        >
          <LogOut className="w-3.5 h-3.5" /> Sign Out
        </button>
      </div>

      {/* 4 KPI Cards (Image 8!) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="ss-card p-4">
          <div className="text-xs text-slate-400">Total Portfolio Value</div>
          <div className="text-2xl font-extrabold font-mono text-white mt-1">{formatINR(portfolio?.current_value)}</div>
          <div className={`text-xs font-mono mt-1 ${(portfolio?.day_change || 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
            {formatINR(portfolio?.day_change)} ({formatPct(portfolio?.day_change_pct)}) today
          </div>
        </div>
        <div className="ss-card p-4">
          <div className="text-xs text-slate-400">Unrealized Gains / P&amp;L</div>
          <div className={`text-2xl font-extrabold font-mono mt-1 ${(portfolio?.unrealized_pnl || 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
            {formatINR(portfolio?.unrealized_pnl)}
          </div>
          <div className="text-xs font-mono text-slate-400 mt-1">Return: {formatPct(portfolio?.unrealized_pnl_pct)}</div>
        </div>
        <div className="ss-card p-4">
          <div className="text-xs text-slate-400">Risk Diagnostics (vs NIFTY)</div>
          <div className="text-lg font-bold font-mono text-cyan-300 mt-1">β {rm.beta ?? '—'} · Sharpe {rm.sharpe_ratio ?? '—'}</div>
          <div className="text-[11px] text-slate-400 mt-1">Vol: {rm.volatility_pct ?? '—'}% · Max DD: {rm.max_drawdown_pct ?? '—'}%</div>
        </div>
        <div className="ss-card p-4">
          <div className="text-xs text-slate-400">Cash Balance</div>
          <div className="text-2xl font-extrabold font-mono text-white mt-1">{formatINR(portfolio?.cash_balance)}</div>
          <div className="text-[11px] text-amber-400 mt-1">Risk Level: {rm.risk_level || 'Moderate'}</div>
        </div>
      </div>

      {/* Portfolio Performance Area Chart + Sector Allocation Donut (Image 8!) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-8 ss-card p-4">
          <h3 className="text-sm font-semibold text-white mb-2 flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-emerald-400" /> Portfolio Performance Curve
          </h3>
          <div className="h-[270px]">
            <ResponsiveContainer>
              <AreaChart data={portfolio?.performance_series || []}>
                <defs>
                  <linearGradient id="pfGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#10b981" stopOpacity={0.35} />
                    <stop offset="100%" stopColor="#10b981" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} tickFormatter={(d) => d.slice(5)} />
                <YAxis domain={['auto', 'auto']} tick={{ fill: '#64748b', fontSize: 10 }} tickFormatter={(v) => `₹${(v / 1000).toFixed(0)}k`} />
                <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155', fontSize: 12 }} formatter={(v: any) => [formatINR(v), 'Value']} />
                <Area type="monotone" dataKey="value" stroke="#10b981" strokeWidth={2} fill="url(#pfGrad)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-4 ss-card p-4">
          <h3 className="text-sm font-semibold text-white mb-2">Sector Allocation</h3>
          <div className="h-44">
            <ResponsiveContainer>
              <PieChart>
                <Pie data={portfolio?.sector_allocation || []} innerRadius={48} outerRadius={74} dataKey="value" nameKey="sector" paddingAngle={2}>
                  {(portfolio?.sector_allocation || []).map((_: any, i: number) => (
                    <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155', fontSize: 11 }} formatter={(v: any) => formatINR(v)} />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="space-y-1.5 text-xs mt-1">
            {(portfolio?.sector_allocation || []).map((s: any, i: number) => (
              <div key={s.sector} className="flex justify-between items-center">
                <span className="flex items-center gap-2 text-slate-300 truncate">
                  <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ background: PIE_COLORS[i % PIE_COLORS.length] }} />
                  {s.sector}
                </span>
                <span className="font-mono text-slate-200">{s.weight_pct}%</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* AI Portfolio Risk Insights */}
      <div className="ss-card p-4 border-l-4 border-l-emerald-500 space-y-1.5">
        <div className="text-xs font-semibold text-emerald-400 flex items-center gap-1.5 uppercase">
          <Sparkles className="w-3.5 h-3.5" /> AI Portfolio Risk &amp; Concentration Analysis
        </div>
        {(portfolio?.ai_insights || []).map((txt: string, i: number) => (
          <p key={i} className="text-xs text-slate-200">• {txt}</p>
        ))}
      </div>

      {/* Market Watch Sparkline Strip (Image 8!) */}
      <div className="ss-card p-4">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
          <div>
            <h3 className="text-sm font-semibold text-white flex items-center gap-1.5"><Star className="w-4 h-4 text-amber-400" /> Personalized Watchlist</h3>
            <p className="text-[11px] text-slate-400">{watchlist?.ai_summary}</p>
          </div>
          <div className="flex gap-2">
            <select value={wSym} onChange={(e) => setWSym(e.target.value)} className="px-2 py-1 rounded bg-slate-900 border border-slate-700 text-xs text-white">
              {stocks.map((s: any) => <option key={s.symbol} value={s.symbol}>{s.short_symbol}</option>)}
            </select>
            <button onClick={async () => { await api.addWatchlist(wSym); loadAll() }} className="px-3 py-1 rounded bg-emerald-600 text-white text-xs font-semibold flex items-center gap-1">
              <Plus className="w-3 h-3" /> Watch
            </button>
          </div>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2.5">
          {(watchlist?.items || []).map((w: any) => {
            const pos = (w.day_change_pct || 0) >= 0
            return (
              <div key={w.id} className="rounded-xl bg-slate-900/80 border border-slate-800 p-2.5 relative group">
                <button
                  onClick={async () => { await api.removeWatchlist(w.symbol); loadAll() }}
                  className="absolute top-1.5 right-1.5 opacity-0 group-hover:opacity-100 text-slate-500 hover:text-rose-400 transition"
                >
                  <Trash2 className="w-3 h-3" />
                </button>
                <button onClick={() => onSelectSymbol(w.symbol)} className="text-left w-full">
                  <div className="text-xs font-bold text-white">{w.short_symbol}</div>
                  <div className="text-[10px] text-slate-400 truncate">{w.sector}</div>
                  <div className="my-1"><Sparkline data={w.sparkline || []} positive={pos} height={28} /></div>
                  <div className="flex justify-between items-baseline font-mono text-[11px]">
                    <span className="text-white">{formatINR(w.last_price, 0)}</span>
                    <span className={pos ? 'text-emerald-400' : 'text-rose-400'}>{formatPct(w.day_change_pct, 1)}</span>
                  </div>
                </button>
              </div>
            )
          })}
        </div>
      </div>

      {/* Holdings Table + Add Holding + Smart Alerts + Upcoming Events */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-7 ss-card p-4 space-y-3 overflow-x-auto">
          <h3 className="text-sm font-semibold text-white">Top Holdings &amp; Manual Entry</h3>
          <form onSubmit={async (e) => {
            e.preventDefault()
            await api.addHolding({ symbol: hSym, quantity: Number(hQty), purchase_price: Number(hPrice), purchase_date: hDate })
            loadAll()
          }} className="grid grid-cols-2 sm:grid-cols-5 gap-2">
            <select value={hSym} onChange={(e) => setHSym(e.target.value)} className="px-2 py-1.5 rounded bg-slate-900 border border-slate-700 text-xs text-white">
              {stocks.map((s: any) => <option key={s.symbol} value={s.symbol}>{s.short_symbol}</option>)}
            </select>
            <input type="number" step="1" value={hQty} onChange={(e) => setHQty(e.target.value)} placeholder="Qty" className="px-2 py-1.5 rounded bg-slate-900 border border-slate-700 text-xs text-white" />
            <input type="number" step="0.01" value={hPrice} onChange={(e) => setHPrice(e.target.value)} placeholder="Buy ₹" className="px-2 py-1.5 rounded bg-slate-900 border border-slate-700 text-xs text-white" />
            <input type="date" value={hDate} onChange={(e) => setHDate(e.target.value)} className="px-2 py-1.5 rounded bg-slate-900 border border-slate-700 text-xs text-white" />
            <button type="submit" className="px-3 py-1.5 rounded bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold">Add Holding</button>
          </form>

          <table className="w-full text-xs">
            <thead>
              <tr className="text-slate-400 border-b border-slate-800 text-right">
                <th className="py-2 text-left">Stock</th>
                <th className="py-2">Qty</th>
                <th className="py-2">Avg Buy</th>
                <th className="py-2">LTP</th>
                <th className="py-2">Value</th>
                <th className="py-2">P&amp;L</th>
                <th className="py-2">Wt %</th>
                <th className="py-2"></th>
              </tr>
            </thead>
            <tbody className="font-mono">
              {(portfolio?.holdings || []).map((h: any) => (
                <tr key={h.id} className="border-b border-slate-800/60 hover:bg-slate-800/40 text-right">
                  <td className="py-2 text-left font-sans font-semibold text-white">{h.short_symbol}</td>
                  <td className="py-2">{h.quantity}</td>
                  <td className="py-2">{formatINR(h.purchase_price, 0)}</td>
                  <td className="py-2">{formatINR(h.current_price, 0)}</td>
                  <td className="py-2">{formatINR(h.current_value, 0)}</td>
                  <td className={`py-2 ${h.unrealized_pnl >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>{formatPct(h.unrealized_pnl_pct, 1)}</td>
                  <td className="py-2 text-cyan-300">{h.weight_pct}%</td>
                  <td className="py-2 pl-2">
                    <button onClick={async () => { await api.deleteHolding(h.id); loadAll() }} className="text-slate-500 hover:text-rose-400"><Trash2 className="w-3.5 h-3.5" /></button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="lg:col-span-5 space-y-4">
          <div className="ss-card p-4 space-y-2.5">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2"><Bell className="w-4 h-4 text-amber-400" /> Smart AI Price &amp; Signal Alerts</h3>
            <form onSubmit={async (e) => {
              e.preventDefault()
              await api.createAlert({ symbol: aSym, alert_type: aType, threshold: Number(aVal) })
              loadAll()
            }} className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              <select value={aSym} onChange={(e) => setASym(e.target.value)} className="px-2 py-1.5 rounded bg-slate-900 border border-slate-700 text-[11px] text-white">
                {stocks.map((s: any) => <option key={s.symbol} value={s.symbol}>{s.short_symbol}</option>)}
              </select>
              <select value={aType} onChange={(e) => setAType(e.target.value)} className="px-2 py-1.5 rounded bg-slate-900 border border-slate-700 text-[11px] text-white">
                <option value="PRICE_ABOVE">Price ≥</option>
                <option value="PRICE_BELOW">Price ≤</option>
                <option value="RSI_ABOVE">RSI ≥</option>
                <option value="RSI_BELOW">RSI ≤</option>
                <option value="SENTIMENT_SHIFT">Sentiment</option>
              </select>
              <input type="number" step="0.1" value={aVal} onChange={(e) => setAVal(e.target.value)} className="px-2 py-1.5 rounded bg-slate-900 border border-slate-700 text-[11px] text-white" />
              <button type="submit" className="px-2 py-1.5 rounded bg-blue-600 text-white text-[11px] font-semibold">Set Alert</button>
            </form>
            <div className="space-y-1.5">
              {alerts.map((al) => (
                <div key={al.id} className="flex items-center justify-between p-2 rounded-lg bg-slate-900/70 border border-slate-800 text-xs">
                  <div>
                    <span className="font-bold text-white">{al.short_symbol}</span>
                    <span className="text-slate-400 ml-1.5 font-mono text-[11px]">{al.alert_type} {al.threshold}</span>
                    {al.triggered && <span className="ml-2 px-1.5 py-0.5 rounded bg-amber-500/20 text-amber-300 text-[10px] font-semibold">TRIGGERED</span>}
                  </div>
                  <button onClick={async () => { await api.deleteAlert(al.id); loadAll() }} className="text-slate-500 hover:text-rose-400"><Trash2 className="w-3.5 h-3.5" /></button>
                </div>
              ))}
            </div>
          </div>

          <div className="ss-card p-4">
            <h3 className="text-sm font-semibold text-white mb-2 flex items-center gap-2"><ShieldAlert className="w-4 h-4 text-cyan-400" /> Upcoming Events</h3>
            <div className="space-y-2">
              {events.slice(0, 3).map((ev) => (
                <div key={ev.id} className="flex items-center justify-between text-xs p-2 rounded bg-slate-900/60 border border-slate-800">
                  <div>
                    <div className="font-semibold text-slate-200">{ev.title}</div>
                    <div className="text-[10px] text-slate-500">{ev.event_date}</div>
                  </div>
                  <span className="px-1.5 py-0.5 rounded bg-blue-500/15 text-blue-300 text-[10px]">{ev.category}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
