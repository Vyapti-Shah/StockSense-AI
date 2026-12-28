import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  TrendingUp, TrendingDown, RefreshCw, ArrowUpRight, Sparkles, BarChart2, FileText, BrainCircuit,
} from 'lucide-react'
import { api } from '../lib/api'
import { useWorkspace } from '../context/WorkspaceContext'
import { Company, MarketIndex, Candle } from '../lib/types'
import { formatINR, formatMarketCap, formatVolume, formatPct, timeAgo } from '../lib/format'
import { CandlestickChart } from '../components/CandlestickChart'
import { RadarHealth } from '../components/RadarHealth'
import { Sparkline } from '../components/Sparkline'

interface Props {
  selectedSymbol: string
  onSelectSymbol: (sym: string) => void
  overview: any
  onRefreshOverview: () => void
}

const TIMEFRAMES = [
  { key: '1d', label: '1D' },
  { key: '1w', label: '1W' },
  { key: '1m', label: '1M' },
  { key: '6m', label: '6M' },
  { key: '1y', label: '1Y' },
  { key: '5y', label: '5Y' },
]

export const Dashboard: React.FC<Props> = ({
  selectedSymbol, onSelectSymbol, overview, onRefreshOverview,
}) => {
  const { state: ws, updateWorkspace } = useWorkspace()
  const [stock, setStock] = useState<Company | null>(null)
  const [candles, setCandles] = useState<Candle[]>([])
  const [period, setPeriodState] = useState(ws.chart_period || '1y')
  const [chartMode, setChartModeState] = useState<'candlestick' | 'area'>(ws.chart_mode || 'candlestick')
  const [showSMA, setShowSMAState] = useState(ws.show_sma ?? true)

  const setPeriod = (p: string) => { setPeriodState(p); updateWorkspace({ chart_period: p }) }
  const setChartMode = (m: 'candlestick' | 'area') => { setChartModeState(m); updateWorkspace({ chart_mode: m }) }
  const setShowSMA = (v: boolean) => { setShowSMAState(v); updateWorkspace({ show_sma: v }) }

  useEffect(() => {
    if (ws.chart_period) setPeriodState(ws.chart_period)
    if (ws.chart_mode) setChartModeState(ws.chart_mode)
    if (ws.show_sma !== undefined) setShowSMAState(ws.show_sma)
  }, [ws.chart_period, ws.chart_mode, ws.show_sma])
  const [refreshing, setRefreshing] = useState(false)
  const [filterText, setFilterText] = useState('')
  const [loadingChart, setLoadingChart] = useState(false)
  const navigate = useNavigate()

  useEffect(() => {
    let active = true
    api.getStock(selectedSymbol).then((d) => active && setStock(d)).catch(() => {})
    return () => { active = false }
  }, [selectedSymbol])

  useEffect(() => {
    let active = true
    setLoadingChart(true)
    api.getHistory(selectedSymbol, period)
      .then((res) => active && setCandles(res.candles || []))
      .catch(() => active && setCandles([]))
      .finally(() => active && setLoadingChart(false))
    return () => { active = false }
  }, [selectedSymbol, period])

  const handleLiveRefresh = async () => {
    setRefreshing(true)
    try {
      await api.refreshStock(selectedSymbol)
      const [s, h] = await Promise.all([api.getStock(selectedSymbol), api.getHistory(selectedSymbol, period)])
      setStock(s)
      setCandles(h.candles || [])
      onRefreshOverview()
    } finally {
      setRefreshing(false)
    }
  }

  const indices: MarketIndex[] = overview?.indices || []
  const stocks: Company[] = (overview?.stocks || []).filter((s: Company) =>
    !filterText.trim() ||
    s.short_symbol.toLowerCase().includes(filterText.toLowerCase()) ||
    s.name.toLowerCase().includes(filterText.toLowerCase())
  )
  const gainers: Company[] = overview?.top_gainers || []
  const losers: Company[] = overview?.top_losers || []
  const isUp = (stock?.day_change_pct || 0) >= 0

  return (
    <div className="space-y-4">
      {/* Top Indian Market Indices Strip (NIFTY 50, SENSEX, BANK NIFTY) */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        {indices.map((idx) => {
          const pos = (idx.day_change_pct || 0) >= 0
          return (
            <button
              key={idx.symbol}
              onClick={() => onSelectSymbol(idx.symbol)}
              className="ss-card ss-card-hover px-4 py-3 flex items-center justify-between text-left transition"
            >
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-bold text-slate-300">{idx.name}</span>
                  <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-400">INDEX</span>
                </div>
                <div className="text-xl font-bold font-mono text-white mt-0.5">
                  {idx.last_price?.toLocaleString('en-IN', { maximumFractionDigits: 2 }) ?? '—'}
                </div>
                <div className={`text-xs font-mono font-medium flex items-center gap-1 ${pos ? 'text-emerald-400' : 'text-rose-400'}`}>
                  {pos ? <TrendingUp className="w-3.5 h-3.5" /> : <TrendingDown className="w-3.5 h-3.5" />}
                  {idx.day_change !== null ? `${idx.day_change > 0 ? '+' : ''}${idx.day_change.toFixed(2)}` : ''} ({formatPct(idx.day_change_pct)})
                </div>
              </div>
              <div className="w-28">
                <Sparkline data={idx.sparkline || []} positive={pos} height={48} />
              </div>
            </button>
          )
        })}
      </div>

      {/* Main 3-Column Quantive / EQUIX Terminal Layout (Images 1 & 2) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Left Sidebar: Live Watchlist & Quick Filter */}
        <aside className="lg:col-span-3 xl:col-span-2 ss-card p-3 flex flex-col max-h-[760px]">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">NSE Watchlist</h3>
            <span className="text-[10px] text-slate-500 font-mono">{stocks.length} stocks</span>
          </div>
          <input
            value={filterText}
            onChange={(e) => setFilterText(e.target.value)}
            placeholder="Quick filter..."
            className="w-full px-2.5 py-1.5 mb-2 text-xs rounded-lg bg-slate-900 border border-slate-800 text-slate-100 placeholder-slate-500 focus:outline-none focus:border-blue-500"
          />
          <div className="overflow-y-auto space-y-1 pr-1 flex-1">
            {stocks.map((s) => {
              const active = s.symbol === selectedSymbol
              const pos = (s.day_change_pct || 0) >= 0
              return (
                <button
                  key={s.symbol}
                  onClick={() => onSelectSymbol(s.symbol)}
                  className={`w-full px-2.5 py-2 rounded-lg flex items-center justify-between text-left transition ${
                    active
                      ? 'bg-blue-600/20 border border-blue-500/50'
                      : 'hover:bg-slate-800/60 border border-transparent'
                  }`}
                >
                  <div className="min-w-0">
                    <div className="text-xs font-bold text-slate-100 truncate">{s.short_symbol}</div>
                    <div className="text-[10px] text-slate-400 truncate max-w-[100px]">{s.name}</div>
                  </div>
                  <div className="text-right font-mono shrink-0 ml-1">
                    <div className="text-xs font-semibold text-slate-100">{formatINR(s.last_price, 1)}</div>
                    <div className={`text-[10px] font-medium ${pos ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {formatPct(s.day_change_pct)}
                    </div>
                  </div>
                </button>
              )
            })}
          </div>
        </aside>

        {/* Center: Primary Interactive Candlestick Chart + Real-Time AI Insights */}
        <section className="lg:col-span-6 xl:col-span-7 flex flex-col gap-4">
          <div className="ss-card p-4">
            {/* Stock Header */}
            <div className="flex flex-wrap items-start justify-between gap-3 mb-3">
              <div>
                <div className="flex items-center gap-2">
                  <span className="w-2.5 h-2.5 rounded-full bg-cyan-400 animate-pulse" />
                  <h1 className="text-lg font-bold text-white">{stock?.name || selectedSymbol}</h1>
                  <span className="text-xs font-mono text-slate-400 px-2 py-0.5 rounded bg-slate-800/80">
                    {stock?.exchange || 'NSE'}:{stock?.short_symbol || selectedSymbol.replace('.NS', '')}
                  </span>
                </div>
                <div className="flex items-baseline gap-3 mt-1.5">
                  <span className="text-3xl font-extrabold font-mono text-white">
                    {formatINR(stock?.last_price)}
                  </span>
                  <span className={`text-sm font-mono font-semibold ${isUp ? 'text-emerald-400' : 'text-rose-400'}`}>
                    {stock?.day_change !== null && stock?.day_change !== undefined ? `${stock.day_change > 0 ? '+' : ''}${stock.day_change.toFixed(2)}` : ''} ({formatPct(stock?.day_change_pct)}) Today
                  </span>
                </div>
                <div className="flex flex-wrap gap-3 mt-1 text-[11px] text-slate-400 font-mono">
                  <span>O: {formatINR(stock?.open_price)}</span>
                  <span>H: {formatINR(stock?.day_high)}</span>
                  <span>L: {formatINR(stock?.day_low)}</span>
                  <span>Vol: {formatVolume(stock?.volume)}</span>
                  <span>52W: {formatINR(stock?.week_52_low, 0)} – {formatINR(stock?.week_52_high, 0)}</span>
                </div>
              </div>

              {/* Action shortcuts */}
              <div className="flex flex-wrap items-center gap-2">
                <button
                  onClick={handleLiveRefresh}
                  disabled={refreshing}
                  className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200 flex items-center gap-1.5 transition"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? 'animate-spin' : ''}`} />
                  Refresh
                </button>
                <button
                  onClick={() => navigate('/analysis')}
                  className="px-2.5 py-1.5 rounded-lg bg-cyan-500/15 border border-cyan-500/30 hover:bg-cyan-500/25 text-xs text-cyan-300 flex items-center gap-1"
                >
                  <BarChart2 className="w-3.5 h-3.5" /> Analyze
                </button>
                <button
                  onClick={() => navigate('/forecast')}
                  className="px-2.5 py-1.5 rounded-lg bg-blue-500/15 border border-blue-500/30 hover:bg-blue-500/25 text-xs text-blue-300 flex items-center gap-1"
                >
                  <BrainCircuit className="w-3.5 h-3.5" /> Forecast
                </button>
                <button
                  onClick={() => navigate('/reports')}
                  className="px-2.5 py-1.5 rounded-lg bg-emerald-500/15 border border-emerald-500/30 hover:bg-emerald-500/25 text-xs text-emerald-300 flex items-center gap-1"
                >
                  <FileText className="w-3.5 h-3.5" /> Report
                </button>
              </div>
            </div>

            {/* Chart Controls */}
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
              <div className="flex items-center gap-1 bg-slate-900/90 p-1 rounded-lg border border-slate-800">
                <button
                  onClick={() => setChartMode('candlestick')}
                  className={`px-2.5 py-1 rounded text-[11px] font-medium ${chartMode === 'candlestick' ? 'bg-slate-700 text-white' : 'text-slate-400 hover:text-white'}`}
                >
                  Candles
                </button>
                <button
                  onClick={() => setChartMode('area')}
                  className={`px-2.5 py-1 rounded text-[11px] font-medium ${chartMode === 'area' ? 'bg-slate-700 text-white' : 'text-slate-400 hover:text-white'}`}
                >
                  Area
                </button>
                <button
                  onClick={() => setShowSMA(!showSMA)}
                  className={`px-2.5 py-1 rounded text-[11px] font-medium ${showSMA ? 'bg-blue-600/30 text-blue-300' : 'text-slate-400 hover:text-white'}`}
                >
                  SMA 20/50
                </button>
              </div>
              <div className="flex items-center gap-1 bg-slate-900/90 p-1 rounded-lg border border-slate-800">
                {TIMEFRAMES.map((tf) => (
                  <button
                    key={tf.key}
                    onClick={() => setPeriod(tf.key)}
                    className={`px-2.5 py-1 rounded text-[11px] font-semibold transition ${
                      period === tf.key ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'
                    }`}
                  >
                    {tf.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="relative">
              {loadingChart && (
                <div className="absolute inset-0 bg-[#0d1321]/60 z-10 flex items-center justify-center text-xs text-slate-400">
                  Updating chart...
                </div>
              )}
              <CandlestickChart candles={candles} height={365} mode={chartMode} showSMA={showSMA} showVolume />
            </div>
          </div>

          {/* Real-time AI Insights Cards (Image 1 bottom row) */}
          <div className="ss-card p-4">
            <div className="flex items-center justify-between mb-3">
              <div className="flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-cyan-400" />
                <h3 className="text-sm font-semibold text-white">Real-time AI News &amp; Sentiment Insights</h3>
              </div>
              <button
                onClick={() => navigate('/news')}
                className="text-xs text-cyan-400 hover:text-cyan-300 flex items-center gap-1"
              >
                Full News Analyzer <ArrowUpRight className="w-3.5 h-3.5" />
              </button>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              {(stock?.ai_insights || []).slice(0, 3).map((ins, i) => {
                const badgeCls =
                  ins.sentiment === 'Positive'
                    ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                    : ins.sentiment === 'Negative'
                    ? 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                    : 'bg-amber-500/15 text-amber-300 border-amber-500/30'
                return (
                  <a
                    key={i}
                    href={ins.url}
                    target="_blank"
                    rel="noreferrer"
                    className="rounded-xl border border-slate-800 bg-slate-900/60 hover:border-blue-500/40 p-3 flex flex-col justify-between transition"
                  >
                    <div>
                      <div className="flex items-center justify-between text-[10px] text-slate-400 mb-1.5">
                        <span className="font-medium truncate max-w-[120px]">{ins.source}</span>
                        <span>{timeAgo(ins.published_at)}</span>
                      </div>
                      <h4 className="text-xs font-semibold text-slate-100 line-clamp-2 mb-1.5">{ins.title}</h4>
                      <p className="text-[11px] text-slate-400 line-clamp-3">{ins.summary}</p>
                    </div>
                    <div className="flex items-center justify-between mt-3">
                      <span className={`text-[10px] px-2 py-0.5 rounded-full border font-semibold ${badgeCls}`}>
                        {ins.sentiment === 'Positive' ? 'Bullish' : ins.sentiment === 'Negative' ? 'Bearish' : 'Neutral'}
                      </span>
                      <span className="text-[10px] font-mono text-slate-500">{ins.confidence}% conf.</span>
                    </div>
                  </a>
                )
              })}
            </div>
          </div>
        </section>

        {/* Right Panel: Performance Summary, Company Health Radar, Volatility & Movers (Image 1) */}
        <aside className="lg:col-span-3 xl:col-span-3 space-y-4">
          <div className="ss-card p-4">
            <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-3">Performance Summary</h3>
            <div className="grid grid-cols-2 gap-2.5">
              <div className="rounded-lg bg-slate-900/80 border border-slate-800 p-2.5">
                <div className="text-[10px] text-slate-400">Market Cap</div>
                <div className="text-sm font-bold font-mono text-white mt-0.5">{formatMarketCap(stock?.market_cap)}</div>
                <div className="mt-1"><Sparkline data={stock?.sparkline || []} positive={isUp} height={28} /></div>
              </div>
              <div className="rounded-lg bg-slate-900/80 border border-slate-800 p-2.5">
                <div className="text-[10px] text-slate-400">EPS (TTM)</div>
                <div className="text-sm font-bold font-mono text-white mt-0.5">{stock?.eps ? `₹${stock.eps.toFixed(2)}` : 'N/A'}</div>
                <div className="text-[10px] text-cyan-400 mt-2">P/E: {stock?.pe_ratio ? `${stock.pe_ratio.toFixed(1)}x` : 'N/A'}</div>
                <div className="text-[10px] text-slate-400">ROE: {stock?.roe ? `${stock.roe.toFixed(1)}%` : 'N/A'}</div>
              </div>
            </div>
          </div>

          <div className="ss-card p-4">
            <div className="flex items-center justify-between mb-1">
              <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">Company Health</h3>
              <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-cyan-500/15 text-cyan-300">
                {stock?.health_label || 'Strong'} · {stock?.sector_score ?? 0}/100
              </span>
            </div>
            <RadarHealth data={stock?.health_radar || []} height={205} />
          </div>

          <div className="ss-card p-4">
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider">Volatility &amp; Momentum</h3>
              <span className={`text-[10px] font-semibold ${(stock?.volatility_20d || 0) > 26 ? 'text-amber-400' : 'text-emerald-400'}`}>
                {(stock?.volatility_20d || 0) > 26 ? 'Elevated' : 'Normal'}
              </span>
            </div>
            <div className="space-y-2.5 text-[11px]">
              {[
                { label: '20D Annualized Vol', val: stock?.volatility_20d || 0, max: 60, color: 'bg-cyan-500', txt: `${(stock?.volatility_20d || 0).toFixed(1)}%` },
                { label: '60D Realized Vol', val: stock?.volatility_60d || 0, max: 60, color: 'bg-blue-500', txt: `${(stock?.volatility_60d || 0).toFixed(1)}%` },
                { label: 'RSI (14)', val: stock?.rsi_14 || 50, max: 100, color: (stock?.rsi_14 || 50) > 70 ? 'bg-rose-500' : (stock?.rsi_14 || 50) < 30 ? 'bg-emerald-500' : 'bg-amber-500', txt: `${(stock?.rsi_14 || 0).toFixed(1)}` },
              ].map((b) => (
                <div key={b.label}>
                  <div className="flex justify-between text-slate-400 mb-1">
                    <span>{b.label}</span>
                    <span className="font-mono text-slate-200">{b.txt}</span>
                  </div>
                  <div className="h-1.5 rounded-full bg-slate-800 overflow-hidden">
                    <div className={`h-full rounded-full ${b.color}`} style={{ width: `${Math.min(100, (b.val / b.max) * 100)}%` }} />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Top Gainers / Losers */}
          <div className="ss-card p-4">
            <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-2.5">Top Movers (NSE)</h3>
            <div className="space-y-1.5 mb-3">
              <div className="text-[10px] text-emerald-400 font-semibold uppercase">Gainers</div>
              {gainers.slice(0, 3).map((g) => (
                <button key={g.symbol} onClick={() => onSelectSymbol(g.symbol)} className="w-full flex justify-between items-center text-xs py-1 hover:bg-slate-800/50 rounded px-1">
                  <span className="font-medium text-slate-200">{g.short_symbol}</span>
                  <span className="font-mono text-emerald-400">{formatPct(g.day_change_pct)}</span>
                </button>
              ))}
            </div>
            <div className="space-y-1.5">
              <div className="text-[10px] text-rose-400 font-semibold uppercase">Losers</div>
              {losers.slice(0, 3).map((l) => (
                <button key={l.symbol} onClick={() => onSelectSymbol(l.symbol)} className="w-full flex justify-between items-center text-xs py-1 hover:bg-slate-800/50 rounded px-1">
                  <span className="font-medium text-slate-200">{l.short_symbol}</span>
                  <span className="font-mono text-rose-400">{formatPct(l.day_change_pct)}</span>
                </button>
              ))}
            </div>
          </div>
        </aside>
      </div>
    </div>
  )
}
