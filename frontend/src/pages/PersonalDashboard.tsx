import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, LineChart, Line, CartesianGrid,
} from 'recharts'
import {
  Wallet, TrendingUp, Bell, Clock, FileText, MessageSquareCode, Download, Star, CheckCircle2, AlertCircle, Sunrise,
} from 'lucide-react'
import { api } from '../lib/api'
import { useAuth } from '../context/AuthContext'
import { formatINR, formatPct } from '../lib/format'
import { CandlestickChart } from '../components/CandlestickChart'
import { Sparkline } from '../components/Sparkline'
import { Candle } from '../lib/types'

interface Props {
  selectedSymbol: string
  onSelectSymbol: (sym: string) => void
  overview: any
}

export const PersonalDashboard: React.FC<Props> = ({ selectedSymbol, onSelectSymbol }) => {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [dash, setDash] = useState<any>(null)
  const [candles, setCandles] = useState<Candle[]>([])
  const [techSeries, setTechSeries] = useState<any[]>([])
  const [stock, setStock] = useState<any>(null)
  const [period, setPeriod] = useState('6m')

  // Quick Paper Trade form (Image 4 right panel!)
  const [tradeSide, setTradeSide] = useState<'BUY' | 'SELL'>('BUY')
  const [tradeQty, setTradeQty] = useState('5')
  const [tradeMsg, setTradeMsg] = useState('')
  const [tradeErr, setTradeErr] = useState('')

  const loadDash = () => api.getPersonalDashboard().then(setDash).catch(() => {})

  useEffect(() => {
    loadDash()
  }, [user])

  useEffect(() => {
    api.getHistory(selectedSymbol, period).then((r) => setCandles(r.candles || [])).catch(() => {})
    api.getStock(selectedSymbol).then(setStock).catch(() => {})
    api.getTechnicals(selectedSymbol, '1y').then((r) => setTechSeries((r.series || []).slice(-60))).catch(() => {})
  }, [selectedSymbol, period])

  const submitTrade = async (e: React.FormEvent) => {
    e.preventDefault()
    setTradeMsg('')
    setTradeErr('')
    try {
      const res = await api.executeTrade({
        symbol: selectedSymbol,
        tx_type: tradeSide,
        quantity: Number(tradeQty),
      })
      setTradeMsg(`${res.tx_type} ${res.quantity} ${selectedSymbol.replace('.NS', '')} @ ${formatINR(res.price)} executed!`)
      loadDash()
    } catch (err: any) {
      setTradeErr(err.message || 'Trade failed.')
    }
  }

  const pf = dash?.portfolio
  const wl = dash?.watchlist || []
  const recent = dash?.recently_viewed || []
  const alerts = dash?.alerts || []
  const reports = dash?.reports || []
  const convs = dash?.conversations || []
  const txs = dash?.transactions || []

  return (
    /* Nexus Trading inspired Personal User Dashboard (Image 4!) */
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-lg font-bold text-white">
            {user?.first_name || user?.full_name}&apos;s Personal Dashboard
          </h1>
          <p className="text-xs text-slate-400">
            Strictly isolated workspace for <span className="text-emerald-400 font-mono">{user?.email}</span> (UID #{user?.user_id || user?.id})
          </p>
        </div>
        <div className="flex gap-2">
          <button onClick={() => navigate('/briefing')} className="px-3 py-1.5 rounded-lg bg-blue-600/25 border border-blue-500/40 hover:bg-blue-600/40 text-xs text-blue-200 font-semibold flex items-center gap-1.5">
            <Sunrise className="w-3.5 h-3.5" /> Morning Brief
          </button>
          <button onClick={() => navigate('/profile')} className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200">
            Account Settings
          </button>
          <button onClick={() => navigate('/portfolio')} className="px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs text-white font-semibold">
            Full Portfolio &amp; Risk
          </button>
        </div>
      </div>

      {/* 3-Column Nexus Trading Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Left Rail: Portfolio Value Curve + My Holdings + My Transactions */}
        <aside className="lg:col-span-3 space-y-4">
          <div className="ss-card p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Portfolio Value</span>
              <span className="text-[10px] font-mono text-emerald-400">{formatPct(pf?.unrealized_pnl_pct)}</span>
            </div>
            <div className="text-2xl font-extrabold font-mono text-white mt-1">
              {formatINR(pf?.current_value)}
            </div>
            <div className={`text-[11px] font-mono mt-0.5 ${(pf?.day_change || 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
              {formatINR(pf?.day_change)} ({formatPct(pf?.day_change_pct)}) Today
            </div>
            <div className="h-32 mt-3">
              <ResponsiveContainer>
                <AreaChart data={pf?.performance_series || []}>
                  <defs>
                    <linearGradient id="nexusPf" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#10b981" stopOpacity={0.35} />
                      <stop offset="100%" stopColor="#10b981" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155', fontSize: 11 }} formatter={(v: any) => formatINR(v)} />
                  <Area type="monotone" dataKey="value" stroke="#10b981" strokeWidth={2} fill="url(#nexusPf)" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="ss-card p-4 space-y-2.5">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-semibold text-white">Holdings</h3>
              <span className="text-[10px] text-emerald-400">{(pf?.holdings || []).length} Active</span>
            </div>
            <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
              {(pf?.holdings || []).map((h: any) => (
                <button
                  key={h.id}
                  onClick={() => onSelectSymbol(h.symbol)}
                  className="w-full flex items-center justify-between p-2 rounded-lg bg-slate-900/70 hover:bg-slate-800/70 transition text-left"
                >
                  <div>
                    <div className="text-xs font-bold text-white">{h.short_symbol}</div>
                    <div className="text-[10px] text-slate-400">{h.quantity} sh · Avg {formatINR(h.purchase_price, 0)}</div>
                  </div>
                  <div className="text-right font-mono">
                    <div className="text-xs text-slate-100">{formatINR(h.current_price, 0)}</div>
                    <div className={`text-[10px] ${h.unrealized_pnl_pct >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {formatPct(h.unrealized_pnl_pct, 1)}
                    </div>
                  </div>
                </button>
              ))}
              {!(pf?.holdings || []).length && (
                <div className="text-xs text-slate-500 py-3">No holdings yet — use Quick Trade on the right to add your first position!</div>
              )}
            </div>
          </div>

          <div className="ss-card p-4 space-y-2">
            <h3 className="text-xs font-semibold text-white flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-cyan-400" /> Recently Viewed Stocks
            </h3>
            <div className="flex flex-wrap gap-1.5">
              {recent.map((r: any) => (
                <button
                  key={r.symbol}
                  onClick={() => onSelectSymbol(r.symbol)}
                  className="px-2.5 py-1 rounded-lg bg-slate-900 border border-slate-700 hover:border-cyan-500/50 text-[11px] font-mono text-slate-200"
                >
                  {r.short_symbol} <span className={(r.day_change_pct || 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'}>{formatPct(r.day_change_pct, 1)}</span>
                </button>
              ))}
              {!recent.length && <span className="text-[11px] text-slate-500">Stocks you open will appear here.</span>}
            </div>
          </div>
        </aside>

        {/* Center Column: TradingView Candlestick + Technicals RSI Strip */}
        <section className="lg:col-span-6 space-y-4">
          <div className="ss-card p-4">
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
              <div>
                <div className="text-base font-bold text-white">{stock?.short_symbol || selectedSymbol} <span className="text-xs font-normal text-slate-400">{stock?.name}</span></div>
                <div className="flex items-baseline gap-2 font-mono">
                  <span className="text-xl font-extrabold text-white">{formatINR(stock?.last_price)}</span>
                  <span className={`text-xs font-semibold ${(stock?.day_change_pct || 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                    {formatPct(stock?.day_change_pct)}
                  </span>
                </div>
              </div>
              <div className="flex gap-1 bg-slate-900 p-1 rounded-lg border border-slate-800">
                {['1m', '6m', '1y', '5y'].map((p) => (
                  <button
                    key={p}
                    onClick={() => setPeriod(p)}
                    className={`px-2.5 py-0.5 rounded text-[11px] font-semibold uppercase ${period === p ? 'bg-emerald-600 text-white' : 'text-slate-400'}`}
                  >
                    {p}
                  </button>
                ))}
              </div>
            </div>
            <CandlestickChart candles={candles} height={310} mode="candlestick" showSMA showVolume />
          </div>

          <div className="ss-card p-4">
            <h3 className="text-xs font-semibold text-white mb-2">Technicals — RSI(14) &amp; Trend</h3>
            <div className="h-36">
              <ResponsiveContainer>
                <LineChart data={techSeries}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 9 }} tickFormatter={(d) => d.slice(5)} />
                  <YAxis domain={[0, 100]} tick={{ fill: '#64748b', fontSize: 9 }} />
                  <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155', fontSize: 11 }} />
                  <Line type="monotone" dataKey="rsi_14" name="RSI(14)" stroke="#10b981" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Saved AI Chats + Saved Reports */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="ss-card p-4 space-y-2">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-semibold text-white flex items-center gap-1.5">
                  <MessageSquareCode className="w-3.5 h-3.5 text-cyan-400" /> Saved AI Chats
                </h3>
                <button onClick={() => navigate('/chat')} className="text-[10px] text-cyan-400 hover:underline">Open FinAI</button>
              </div>
              {convs.map((cv: any) => (
                <button key={cv.id} onClick={() => navigate('/chat')} className="w-full text-left p-2 rounded-lg bg-slate-900/70 hover:bg-slate-800/70 border border-slate-800">
                  <div className="text-xs text-slate-200 truncate">{cv.title}</div>
                  <div className="text-[10px] text-slate-500">{cv.message_count} messages · {cv.updated_at?.slice(0, 10)}</div>
                </button>
              ))}
              {!convs.length && <div className="text-[11px] text-slate-500">Your FinAI conversations save here automatically.</div>}
            </div>

            <div className="ss-card p-4 space-y-2">
              <div className="flex items-center justify-between">
                <h3 className="text-xs font-semibold text-white flex items-center gap-1.5">
                  <FileText className="w-3.5 h-3.5 text-emerald-400" /> My Research Reports
                </h3>
                <button onClick={() => navigate('/reports')} className="text-[10px] text-emerald-400 hover:underline">New Report</button>
              </div>
              {reports.map((r: any) => (
                <div key={r.id} className="p-2 rounded-lg bg-slate-900/70 border border-slate-800 flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="text-xs text-slate-200 truncate">{r.title}</div>
                    <div className="text-[10px] text-slate-500">{r.generated_at?.slice(0, 10)}</div>
                  </div>
                  <a href={r.pdf_url} target="_blank" rel="noreferrer" className="text-emerald-400 hover:text-emerald-300 shrink-0"><Download className="w-3.5 h-3.5" /></a>
                </div>
              ))}
              {!reports.length && <div className="text-[11px] text-slate-500">Generate a PDF report to save it here.</div>}
            </div>
          </div>
        </section>

        {/* Right Rail: Quick Paper Trade + Watchlist + Alerts + Account Summary (Image 4!) */}
        <aside className="lg:col-span-3 space-y-4">
          <div className="ss-card p-4 space-y-3">
            <h3 className="text-xs font-semibold text-white">Quick Paper Trade — {selectedSymbol.replace('.NS', '')}</h3>
            <div className="grid grid-cols-2 gap-1 p-1 rounded-lg bg-slate-900 border border-slate-800">
              <button
                onClick={() => setTradeSide('BUY')}
                className={`py-1.5 rounded text-xs font-bold transition ${tradeSide === 'BUY' ? 'bg-emerald-600 text-white' : 'text-slate-400'}`}
              >
                Buy
              </button>
              <button
                onClick={() => setTradeSide('SELL')}
                className={`py-1.5 rounded text-xs font-bold transition ${tradeSide === 'SELL' ? 'bg-rose-600 text-white' : 'text-slate-400'}`}
              >
                Sell
              </button>
            </div>
            <form onSubmit={submitTrade} className="space-y-2.5">
              <div className="flex justify-between text-xs text-slate-400">
                <span>Market Price</span>
                <span className="font-mono text-white">{formatINR(stock?.last_price)}</span>
              </div>
              <div>
                <label className="block text-[10px] text-slate-400 mb-1">Quantity</label>
                <input
                  type="number"
                  min="1"
                  step="1"
                  value={tradeQty}
                  onChange={(e) => setTradeQty(e.target.value)}
                  className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs font-mono text-white"
                />
              </div>
              <div className="flex justify-between text-xs text-slate-400">
                <span>Est. Order Value</span>
                <span className="font-mono text-cyan-300">{formatINR((stock?.last_price || 0) * Number(tradeQty || 0))}</span>
              </div>
              {tradeMsg && <div className="text-[11px] text-emerald-300 flex items-center gap-1"><CheckCircle2 className="w-3.5 h-3.5" /> {tradeMsg}</div>}
              {tradeErr && <div className="text-[11px] text-rose-300 flex items-center gap-1"><AlertCircle className="w-3.5 h-3.5" /> {tradeErr}</div>}
              <button
                type="submit"
                className={`w-full py-2.5 rounded-lg text-xs font-bold text-white ${tradeSide === 'BUY' ? 'bg-emerald-600 hover:bg-emerald-500' : 'bg-rose-600 hover:bg-rose-500'}`}
              >
                {tradeSide === 'BUY' ? 'Buy' : 'Sell'} {selectedSymbol.replace('.NS', '')}
              </button>
            </form>
          </div>

          <div className="ss-card p-4 space-y-2">
            <h3 className="text-xs font-semibold text-white flex items-center gap-1.5">
              <Star className="w-3.5 h-3.5 text-amber-400" /> My Watchlist
            </h3>
            <div className="space-y-1.5 max-h-48 overflow-y-auto pr-1">
              {wl.map((w: any) => (
                <button key={w.symbol} onClick={() => onSelectSymbol(w.symbol)} className="w-full flex items-center justify-between gap-2 p-1.5 rounded hover:bg-slate-800/60">
                  <span className="text-xs font-bold text-slate-100 w-16 text-left truncate">{w.short_symbol}</span>
                  <div className="flex-1 max-w-[60px]"><Sparkline data={w.sparkline || []} positive={(w.day_change_pct || 0) >= 0} height={22} /></div>
                  <span className={`font-mono text-[11px] ${(w.day_change_pct || 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>{formatPct(w.day_change_pct, 1)}</span>
                </button>
              ))}
              {!wl.length && <div className="text-[11px] text-slate-500">Your watchlist is empty.</div>}
            </div>
          </div>

          <div className="ss-card p-4 space-y-2">
            <h3 className="text-xs font-semibold text-white flex items-center gap-1.5">
              <Bell className="w-3.5 h-3.5 text-amber-400" /> My Alerts ({alerts.length})
            </h3>
            {alerts.slice(0, 4).map((a: any) => (
              <div key={a.id} className="text-[11px] flex justify-between p-1.5 rounded bg-slate-900/70 border border-slate-800">
                <span className="text-slate-200 font-semibold">{a.short_symbol}</span>
                <span className="font-mono text-slate-400">{a.alert_type} {a.threshold}</span>
              </div>
            ))}
            {!alerts.length && <div className="text-[11px] text-slate-500">No custom alerts configured.</div>}
          </div>

          <div className="ss-card p-4">
            <div className="flex items-center gap-1.5 text-[11px] text-slate-400">
              <Wallet className="w-3.5 h-3.5 text-emerald-400" /> Account Summary (Buying Power)
            </div>
            <div className="text-2xl font-extrabold font-mono text-white mt-1">{formatINR(pf?.cash_balance)}</div>
            <div className="text-[10px] text-slate-500 mt-0.5 flex items-center gap-1">
              <TrendingUp className="w-3 h-3 text-emerald-400" /> Total Net Value: {formatINR(pf?.account_value)}
            </div>
            {txs.length > 0 && (
              <div className="mt-2 pt-2 border-t border-slate-800 text-[10px] text-slate-400">
                Last trade: <span className={txs[0].tx_type === 'BUY' ? 'text-emerald-400' : 'text-rose-400'}>{txs[0].tx_type}</span> {txs[0].quantity} {txs[0].short_symbol} @ {formatINR(txs[0].price, 0)}
              </div>
            )}
          </div>
        </aside>
      </div>
    </div>
  )
}
