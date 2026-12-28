import React, { useEffect, useState } from 'react'
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, BarChart, Bar,
} from 'recharts'
import { AlertTriangle, Sparkles, TrendingUp, ShieldAlert, Activity, Info } from 'lucide-react'
import { api } from '../lib/api'
import { useWorkspace } from '../context/WorkspaceContext'
import { formatINR, formatMarketCap } from '../lib/format'
import { GaugeRing } from '../components/GaugeRing'

interface Props {
  selectedSymbol: string
  onSelectSymbol?: (sym: string) => void
  overview?: any
}

const QUICK_PICKS = ['RELIANCE.NS', 'TCS.NS', 'INFY.NS', 'HDFCBANK.NS', 'ICICIBANK.NS', 'SBIN.NS', 'BHARTIARTL.NS', 'ITC.NS', 'LT.NS', 'ETERNAL.NS']

export const Analysis: React.FC<Props> = ({ selectedSymbol, onSelectSymbol, overview }) => {
  const { state: ws, updateWorkspace } = useWorkspace()
  const [data, setData] = useState<any>(null)
  const [tab, setTabState] = useState<'fundamentals' | 'technicals' | 'financials' | 'anomalies'>(ws.analysis_tab || 'fundamentals')
  const [loading, setLoading] = useState(true)
  const setTab = (t: 'fundamentals' | 'technicals' | 'financials' | 'anomalies') => {
    setTabState(t)
    updateWorkspace({ analysis_tab: t })
  }
  useEffect(() => {
    if (ws.analysis_tab) setTabState(ws.analysis_tab)
  }, [ws.analysis_tab])
  const stocks = overview?.stocks || []
  const indices = overview?.indices || []
  const isIndex = selectedSymbol.startsWith('^')

  useEffect(() => {
    let active = true
    setLoading(true)
    api.getFullAnalysis(selectedSymbol)
      .then((res) => active && setData(res))
      .catch(() => active && setData(null))
      .finally(() => active && setLoading(false))
    return () => { active = false }
  }, [selectedSymbol])

  if (loading) {
    return <div className="ss-card p-12 text-center text-slate-400">Running fundamental, technical &amp; Isolation Forest analysis on {selectedSymbol}...</div>
  }
  if (!data) {
    return <div className="ss-card p-12 text-center text-rose-400">Unable to load analysis for {selectedSymbol}.</div>
  }

  const fa = data.fundamentals
  const ta = data.technicals
  const an = data.anomalies

  return (
    <div className="space-y-4">
      {/* Inline Company Selector Bar — switch directly inside Analysis without returning to Market */}
      <div className="ss-card p-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Select Company:</span>
          <select
            value={selectedSymbol}
            onChange={(e) => onSelectSymbol?.(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs font-semibold text-white focus:outline-none focus:border-blue-500 min-w-[230px]"
          >
            <optgroup label="NSE Companies (Fundamentals + Technicals)">
              {stocks.length > 0
                ? stocks.map((s: any) => (
                    <option key={s.symbol} value={s.symbol}>
                      {s.short_symbol} — {s.name} ({formatINR(s.last_price, 0)})
                    </option>
                  ))
                : QUICK_PICKS.map((sym) => (
                    <option key={sym} value={sym}>{sym.replace('.NS', '')}</option>
                  ))}
            </optgroup>
            {indices.length > 0 && (
              <optgroup label="Market Indices (Technicals Only)">
                {indices.map((idx: any) => (
                  <option key={idx.symbol} value={idx.symbol}>
                    {idx.name} (Index)
                  </option>
                ))}
              </optgroup>
            )}
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {QUICK_PICKS.map((sym) => {
            const active = selectedSymbol === sym
            return (
              <button
                key={sym}
                onClick={() => onSelectSymbol?.(sym)}
                className={`px-2.5 py-1 rounded-full text-[11px] font-semibold border transition ${
                  active
                    ? 'bg-blue-600 border-blue-500 text-white'
                    : 'bg-slate-900 border-slate-700 text-slate-400 hover:text-white hover:border-slate-500'
                }`}
              >
                {sym.replace('.NS', '')}
              </button>
            )
          })}
        </div>
      </div>

      {/* Helpful banner when viewing a market index instead of an individual company */}
      {isIndex && (
        <div className="rounded-xl border border-blue-500/35 bg-blue-500/10 px-4 py-3 flex flex-wrap items-center justify-between gap-3 text-xs text-blue-200">
          <div className="flex items-center gap-2">
            <Info className="w-4 h-4 shrink-0 text-blue-400" />
            <span>
              <strong>{fa.name}</strong> is a market index, not a single company — fundamental ratios (P/E, EPS, ROE, ROCE) show <strong>N/A</strong>. Technical indicators &amp; Anomaly Detection still work!
            </span>
          </div>
          <button
            onClick={() => onSelectSymbol?.('RELIANCE.NS')}
            className="px-3 py-1 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-semibold text-[11px]"
          >
            Switch to RELIANCE
          </button>
        </div>
      )}

      {/* BCA Research-style Header Banner (Image 3) */}
      <div className="ss-card p-5 flex flex-wrap items-center justify-between gap-6">
        <div className="space-y-1 max-w-xl">
          <div className="flex items-center gap-2 text-xs text-cyan-400 font-medium">
            <span>{fa.sector}</span>
            <span>·</span>
            <span className="text-slate-400">{fa.industry}</span>
          </div>
          <h1 className="text-2xl font-extrabold text-white tracking-tight">
            {fa.short_symbol}:NSE <span className="text-slate-400 font-normal text-lg">{fa.name}</span>
          </h1>
          <div className="flex flex-wrap gap-6 pt-2 text-sm">
            <div>
              <div className="text-[11px] text-slate-400">Last Price (INR)</div>
              <div className="font-mono font-bold text-white text-lg">{formatINR(fa.last_price)}</div>
            </div>
            <div>
              <div className="text-[11px] text-slate-400">Market Cap</div>
              <div className="font-mono font-bold text-white text-lg">{formatMarketCap(fa.market_cap)}</div>
            </div>
            <div>
              <div className="text-[11px] text-slate-400">Technical Regime</div>
              <div className={`font-semibold text-lg ${ta.overall_signal === 'Bullish' ? 'text-emerald-400' : ta.overall_signal === 'Bearish' ? 'text-rose-400' : 'text-amber-400'}`}>
                {ta.overall_signal}
              </div>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-6">
          <GaugeRing value={fa.sector_score} label="Sector Factor Score" sublabel={fa.health_label} color="#10b981" size={108} />
          <GaugeRing value={fa.global_score} label="NSE Universe Score" sublabel="Rank" color="#06b6d4" size={108} />
          <GaugeRing value={ta.technical_score || 50} label="Technical Score" sublabel={ta.overall_signal} color="#3b82f6" size={108} />
        </div>
      </div>

      {/* AI Grounded Explanation Box */}
      <div className="ss-card p-4 border-l-4 border-l-cyan-500">
        <div className="flex items-center gap-2 text-cyan-400 text-xs font-semibold uppercase mb-1">
          <Sparkles className="w-3.5 h-3.5" /> AI Fundamental Explanation (Computed from Actual Metrics)
        </div>
        <p className="text-sm text-slate-200 leading-relaxed">{fa.ai_explanation}</p>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2">
        {[
          { id: 'fundamentals', label: 'Factor Breakdown (Stock vs Sector)' },
          { id: 'technicals', label: 'Technical Indicators & Levels' },
          { id: 'financials', label: 'Financial Statements & Quarterly Analyzer' },
          { id: 'anomalies', label: `Unusual Activity Detector (${an.anomaly_count})` },
        ].map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id as any)}
            className={`px-4 py-2 rounded-lg text-xs font-semibold transition ${
              tab === t.id ? 'bg-blue-600 text-white' : 'bg-slate-900 border border-slate-800 text-slate-400 hover:text-white'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === 'fundamentals' && (
        <div className="grid grid-cols-1 xl:grid-cols-12 gap-4">
          {/* Factor Breakdown Table with horizontal bars (Image 3 style) */}
          <div className="xl:col-span-7 ss-card p-4 overflow-x-auto">
            <h3 className="text-sm font-semibold text-white mb-3">Factor Breakdown — {fa.short_symbol} vs Sector &amp; Universe</h3>
            <table className="w-full text-xs">
              <thead>
                <tr className="text-slate-400 border-b border-slate-800 text-left">
                  <th className="py-2 pr-3">Statistic</th>
                  <th className="py-2 px-2 text-right">{fa.short_symbol}</th>
                  <th className="py-2 px-2 text-right">Sector</th>
                  <th className="py-2 px-2 text-right">Universe</th>
                  <th className="py-2 px-2 w-32">Factor Score</th>
                  <th className="py-2 pl-2 text-right">Wt %</th>
                </tr>
              </thead>
              <tbody>
                {fa.factor_breakdown.map((row: any) => {
                  const good = row.factor_score >= 50
                  return (
                    <tr key={row.key} className="border-b border-slate-800/60 hover:bg-slate-800/40">
                      <td className="py-2 pr-3">
                        <div className="font-medium text-slate-200">{row.metric}</div>
                        <div className="text-[10px] text-slate-500">{row.description}</div>
                      </td>
                      <td className="py-2 px-2 text-right font-mono font-semibold text-white">
                        {row.value !== null ? (row.unit === '₹' ? `₹${row.value}` : `${row.value}${row.unit}`) : 'N/A'}
                      </td>
                      <td className="py-2 px-2 text-right font-mono text-slate-400">
                        {row.sector_avg !== null ? (row.unit === '₹' ? `₹${row.sector_avg}` : `${row.sector_avg}${row.unit}`) : 'N/A'}
                      </td>
                      <td className="py-2 px-2 text-right font-mono text-slate-500">
                        {row.universe_avg !== null ? (row.unit === '₹' ? `₹${row.universe_avg}` : `${row.universe_avg}${row.unit}`) : 'N/A'}
                      </td>
                      <td className="py-2 px-2">
                        <div className="flex items-center gap-2">
                          <div className="flex-1 h-2 bg-slate-800 rounded-full overflow-hidden">
                            <div
                              className={`h-full rounded-full ${good ? 'bg-emerald-500' : 'bg-rose-500'}`}
                              style={{ width: `${Math.min(100, row.factor_score)}%` }}
                            />
                          </div>
                          <span className={`font-mono text-[10px] w-7 text-right ${good ? 'text-emerald-400' : 'text-rose-400'}`}>
                            {Math.round(row.factor_score)}
                          </span>
                        </div>
                      </td>
                      <td className="py-2 pl-2 text-right font-mono text-slate-400">{row.factor_weight}%</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          {/* Price vs Moving Averages Trend Chart */}
          <div className="xl:col-span-5 ss-card p-4">
            <h3 className="text-sm font-semibold text-white mb-1">Price vs Moving Averages</h3>
            <p className="text-[11px] text-slate-400 mb-3">Close price overlaid against SMA 20, SMA 50 &amp; Bollinger envelope</p>
            <div className="h-[340px]">
              <ResponsiveContainer>
                <LineChart data={ta.series || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} tickFormatter={(d) => d.slice(5)} />
                  <YAxis domain={['auto', 'auto']} tick={{ fill: '#64748b', fontSize: 10 }} />
                  <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155', fontSize: 12 }} />
                  <Line type="monotone" dataKey="close" name="Close" stroke="#10b981" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="sma_20" name="SMA 20" stroke="#3b82f6" strokeWidth={1.3} dot={false} />
                  <Line type="monotone" dataKey="sma_50" name="SMA 50" stroke="#f59e0b" strokeWidth={1.3} dot={false} />
                  <Line type="monotone" dataKey="bb_upper" name="BB Upper" stroke="#475569" strokeDasharray="4 4" strokeWidth={1} dot={false} />
                  <Line type="monotone" dataKey="bb_lower" name="BB Lower" stroke="#475569" strokeDasharray="4 4" strokeWidth={1} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {tab === 'technicals' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
          <div className="lg:col-span-5 ss-card p-4 space-y-3">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Activity className="w-4 h-4 text-cyan-400" /> Indicator Signal Matrix
            </h3>
            <div className="grid grid-cols-2 gap-2 text-xs">
              <div className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800">
                <div className="text-slate-400 text-[10px]">Support Levels</div>
                <div className="font-mono text-emerald-400 font-semibold">{(ta.support_levels || []).map((v: number) => `₹${v}`).join(' / ')}</div>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800">
                <div className="text-slate-400 text-[10px]">Resistance Levels</div>
                <div className="font-mono text-rose-400 font-semibold">{(ta.resistance_levels || []).map((v: number) => `₹${v}`).join(' / ')}</div>
              </div>
              <div className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800 col-span-2">
                <div className="text-slate-400 text-[10px]">Moving Average Regime</div>
                <div className="font-semibold text-cyan-300">{ta.crossover}</div>
              </div>
            </div>
            <div className="space-y-2">
              {(ta.signals || []).map((sig: any, idx: number) => {
                const cls = sig.signal === 'Bullish' ? 'text-emerald-400 bg-emerald-500/10' : sig.signal === 'Bearish' ? 'text-rose-400 bg-rose-500/10' : 'text-amber-300 bg-amber-500/10'
                return (
                  <div key={idx} className="p-2.5 rounded-lg border border-slate-800/80 bg-slate-900/50">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-slate-200">{sig.indicator} <span className="font-mono text-slate-400 ml-1">{sig.value}</span></span>
                      <span className={`text-[10px] px-2 py-0.5 rounded-full font-semibold ${cls}`}>{sig.signal}</span>
                    </div>
                    <p className="text-[11px] text-slate-400 mt-1">{sig.note}</p>
                  </div>
                )
              })}
            </div>
          </div>

          <div className="lg:col-span-7 space-y-4">
            <div className="ss-card p-4">
              <h3 className="text-sm font-semibold text-white mb-2">RSI (14) Momentum Oscillator</h3>
              <div className="h-[200px]">
                <ResponsiveContainer>
                  <LineChart data={ta.series || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} tickFormatter={(d) => d.slice(5)} />
                    <YAxis domain={[0, 100]} tick={{ fill: '#64748b', fontSize: 10 }} />
                    <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155', fontSize: 12 }} />
                    <Line type="monotone" dataKey="rsi_14" name="RSI(14)" stroke="#06b6d4" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
            <div className="ss-card p-4">
              <h3 className="text-sm font-semibold text-white mb-2">MACD (12, 26, 9)</h3>
              <div className="h-[200px]">
                <ResponsiveContainer>
                  <BarChart data={(ta.series || []).slice(-90)}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} tickFormatter={(d) => d.slice(5)} />
                    <YAxis tick={{ fill: '#64748b', fontSize: 10 }} />
                    <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155', fontSize: 12 }} />
                    <Bar dataKey="macd_hist" name="MACD Histogram" fill="#3b82f6" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === 'financials' && (
        <div className="space-y-4">
          <div className="ss-card p-4 border-l-4 border-l-blue-500">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2 mb-1">
              <TrendingUp className="w-4 h-4 text-blue-400" /> Quarterly Results Analyzer
            </h3>
            <p className="text-xs text-slate-300">{fa.quarterly_analysis?.summary}</p>
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="ss-card p-4 overflow-x-auto">
              <h3 className="text-sm font-semibold text-white mb-3">Annual Statements (₹ Crores)</h3>
              <table className="w-full text-xs font-mono">
                <thead>
                  <tr className="text-slate-400 border-b border-slate-800 text-right">
                    <th className="py-2 text-left">Period</th>
                    <th className="py-2">Revenue</th>
                    <th className="py-2">Net Profit</th>
                    <th className="py-2">EPS</th>
                    <th className="py-2">FCF</th>
                  </tr>
                </thead>
                <tbody>
                  {(fa.annual_financials || []).map((s: any) => (
                    <tr key={s.period_end} className="border-b border-slate-800/60 text-right">
                      <td className="py-2 text-left text-slate-200">{s.period_end}</td>
                      <td className="py-2">{s.revenue ? (s.revenue / 1e7).toLocaleString('en-IN', { maximumFractionDigits: 0 }) : 'N/A'}</td>
                      <td className="py-2 text-emerald-400">{s.net_income ? (s.net_income / 1e7).toLocaleString('en-IN', { maximumFractionDigits: 0 }) : 'N/A'}</td>
                      <td className="py-2">{s.eps ? `₹${s.eps.toFixed(1)}` : 'N/A'}</td>
                      <td className="py-2 text-cyan-400">{s.free_cash_flow ? (s.free_cash_flow / 1e7).toLocaleString('en-IN', { maximumFractionDigits: 0 }) : 'N/A'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="ss-card p-4">
              <h3 className="text-sm font-semibold text-white mb-3">Revenue vs Net Profit Trend (₹ Cr)</h3>
              <div className="h-[260px]">
                <ResponsiveContainer>
                  <BarChart data={(fa.annual_financials || []).map((s: any) => ({
                    period: s.period_end.slice(0, 4),
                    Revenue: s.revenue ? Math.round(s.revenue / 1e7) : 0,
                    Profit: s.net_income ? Math.round(s.net_income / 1e7) : 0,
                  }))}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="period" tick={{ fill: '#94a3b8', fontSize: 11 }} />
                    <YAxis tick={{ fill: '#64748b', fontSize: 10 }} />
                    <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155', fontSize: 12 }} />
                    <Bar dataKey="Revenue" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="Profit" fill="#10b981" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === 'anomalies' && (
        <div className="ss-card p-4 space-y-3">
          <div className="flex items-start justify-between gap-4">
            <div>
              <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                <ShieldAlert className="w-4 h-4 text-amber-400" /> Unusual Market Activity Detector (Isolation Forest + Z-Score)
              </h3>
              <p className="text-xs text-slate-400 mt-1">{an.summary}</p>
            </div>
            {an.latest_alert && (
              <span className="px-2.5 py-1 rounded-full bg-amber-500/20 border border-amber-500/40 text-amber-300 text-xs font-semibold flex items-center gap-1 shrink-0">
                <AlertTriangle className="w-3.5 h-3.5" /> Recent Alert
              </span>
            )}
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="text-slate-400 border-b border-slate-800 text-left">
                  <th className="py-2">Date</th>
                  <th className="py-2 text-right">Close</th>
                  <th className="py-2 text-right">Return %</th>
                  <th className="py-2 text-right">Vol Ratio</th>
                  <th className="py-2 text-center">Severity</th>
                  <th className="py-2 pl-3">Detected Anomaly Reason</th>
                </tr>
              </thead>
              <tbody>
                {(an.events || []).map((e: any) => (
                  <tr key={e.date} className="border-b border-slate-800/60 hover:bg-slate-800/40">
                    <td className="py-2 font-mono text-slate-200">{e.date}</td>
                    <td className="py-2 text-right font-mono">{formatINR(e.close)}</td>
                    <td className={`py-2 text-right font-mono font-semibold ${e.return_pct >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {e.return_pct > 0 ? '+' : ''}{e.return_pct}%
                    </td>
                    <td className="py-2 text-right font-mono text-cyan-300">{e.volume_ratio}x</td>
                    <td className="py-2 text-center">
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${e.severity === 'High' ? 'bg-rose-500/20 text-rose-300' : 'bg-amber-500/20 text-amber-300'}`}>
                        {e.severity}
                      </span>
                    </td>
                    <td className="py-2 pl-3 text-slate-300">{e.reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
