import React, { useEffect, useState } from 'react'
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, Legend } from 'recharts'
import { GitCompareArrows, Sparkles } from 'lucide-react'
import { api } from '../lib/api'
import { useWorkspace } from '../context/WorkspaceContext'
import { formatINR, formatPct } from '../lib/format'

interface Props {
  overview: any
}

const COMP_METRICS = [
  { label: 'EPS (TTM)', key: 'eps', higher: true, unit: '₹' },
  { label: 'P/E Ratio', key: 'pe_ratio', higher: false, unit: 'x' },
  { label: 'P/B Ratio', key: 'pb_ratio', higher: false, unit: 'x' },
  { label: 'ROE (%)', key: 'roe', higher: true, unit: '%' },
  { label: 'ROCE (%)', key: 'roce', higher: true, unit: '%' },
  { label: 'Revenue Growth', key: 'revenue_growth', higher: true, unit: '%' },
  { label: 'Net Margin', key: 'net_profit_margin', higher: true, unit: '%' },
  { label: 'Debt / Equity', key: 'debt_to_equity', higher: false, unit: 'x' },
  { label: 'Period Return', key: 'period_return_pct', higher: true, unit: '%' },
]

export const Compare: React.FC<Props> = ({ overview }) => {
  const { state: ws, updateWorkspace } = useWorkspace()
  const stocks = overview?.stocks || []
  const [symA, setSymAState] = useState(ws.compare_a || 'TCS.NS')
  const [symB, setSymBState] = useState(ws.compare_b || 'INFY.NS')
  const [period, setPeriodState] = useState(ws.compare_period || '1y')
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const setSymA = (v: string) => { setSymAState(v); updateWorkspace({ compare_a: v }) }
  const setSymB = (v: string) => { setSymBState(v); updateWorkspace({ compare_b: v }) }
  const setPeriod = (v: string) => { setPeriodState(v); updateWorkspace({ compare_period: v }) }
  useEffect(() => {
    if (ws.compare_a) setSymAState(ws.compare_a)
    if (ws.compare_b) setSymBState(ws.compare_b)
    if (ws.compare_period) setPeriodState(ws.compare_period)
  }, [ws.compare_a, ws.compare_b, ws.compare_period])

  useEffect(() => {
    setLoading(true)
    api.compare([symA, symB], period)
      .then(setData)
      .catch(() => {})
      .finally(() => setLoading(false))
  }, [symA, symB, period])

  const a = data?.companies?.[0]
  const b = data?.companies?.[1]

  return (
    <div className="space-y-4">
      {/* Controls & Quick Presets */}
      <div className="ss-card p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-3">
          <GitCompareArrows className="w-5 h-5 text-cyan-400" />
          <select value={symA} onChange={(e) => setSymA(e.target.value)} className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white">
            {stocks.map((s: any) => <option key={s.symbol} value={s.symbol}>{s.short_symbol} — {s.name}</option>)}
          </select>
          <span className="text-slate-500 font-bold text-xs">VS</span>
          <select value={symB} onChange={(e) => setSymB(e.target.value)} className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white">
            {stocks.map((s: any) => <option key={s.symbol} value={s.symbol}>{s.short_symbol} — {s.name}</option>)}
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {[
            ['TCS.NS', 'INFY.NS', 'TCS vs INFY'],
            ['HDFCBANK.NS', 'ICICIBANK.NS', 'HDFC vs ICICI'],
            ['RELIANCE.NS', 'ADANIENT.NS', 'RELIANCE vs ADANI'],
          ].map(([x, y, lbl]) => (
            <button key={lbl} onClick={() => { setSymA(x); setSymB(y) }} className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-[11px] text-slate-300">
              {lbl}
            </button>
          ))}
          <div className="flex gap-1 ml-2 bg-slate-900 p-1 rounded-lg border border-slate-800">
            {['1y', '3y', '5y'].map((p) => (
              <button key={p} onClick={() => setPeriod(p)} className={`px-2.5 py-0.5 rounded text-[11px] font-semibold uppercase ${period === p ? 'bg-blue-600 text-white' : 'text-slate-400'}`}>
                {p}
              </button>
            ))}
          </div>
        </div>
      </div>

      {loading && <div className="ss-card p-10 text-center text-slate-400 text-sm">Comparing companies...</div>}

      {!loading && a && b && (
        <>
          {/* MaliTablolar-style Butterfly Head-to-Head Bars (Image 7!) */}
          <div className="ss-card p-5 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <div className="flex items-center gap-3">
                <div className="px-3 py-1.5 rounded-lg bg-slate-800 font-bold text-white text-sm">{a.short_symbol}</div>
                <span className="text-2xl font-extrabold font-mono text-emerald-400">{a.comparison_score}</span>
                <div className="text-xs text-slate-400 hidden sm:block">{formatINR(a.last_price)} · {a.sentiment_label} news</div>
              </div>
              <div className="text-xs font-mono text-slate-400 uppercase">{period} HEAD-TO-HEAD</div>
              <div className="flex items-center gap-3">
                <div className="text-xs text-slate-400 hidden sm:block">{a.sector === b.sector ? b.sentiment_label + ' news · ' : ''}{formatINR(b.last_price)}</div>
                <span className="text-2xl font-extrabold font-mono text-cyan-400">{b.comparison_score}</span>
                <div className="px-3 py-1.5 rounded-lg bg-emerald-600/25 border border-emerald-500/40 font-bold text-emerald-300 text-sm">{b.short_symbol}</div>
              </div>
            </div>

            <div className="space-y-2.5">
              {COMP_METRICS.map((m) => {
                const va = a[m.key]
                const vb = b[m.key]
                const hasBoth = va !== null && va !== undefined && vb !== null && vb !== undefined
                const aWins = hasBoth ? (m.higher ? va >= vb : va <= vb) : false
                const bWins = hasBoth ? !aWins : false
                const maxAbs = Math.max(Math.abs(va || 0), Math.abs(vb || 0), 1e-4)
                const wa = va !== null && va !== undefined ? Math.max(8, Math.min(100, (Math.abs(va) / maxAbs) * 100)) : 0
                const wb = vb !== null && vb !== undefined ? Math.max(8, Math.min(100, (Math.abs(vb) / maxAbs) * 100)) : 0

                return (
                  <div key={m.key} className="grid grid-cols-12 items-center gap-2">
                    {/* Left Bar (A) */}
                    <div className="col-span-5 flex items-center justify-end gap-2">
                      <span className="font-mono text-xs text-slate-200 w-16 text-right">
                        {va !== null && va !== undefined ? `${Number(va).toFixed(1)}${m.unit}` : 'N/A'}
                      </span>
                      <div className="flex-1 h-6 bg-slate-900 rounded-l overflow-hidden flex justify-end">
                        <div
                          className={`h-full transition-all duration-500 ${aWins ? 'bg-emerald-500/80' : 'bg-rose-500/70'}`}
                          style={{ width: `${wa}%` }}
                        />
                      </div>
                    </div>
                    {/* Center Metric Label */}
                    <div className="col-span-2 text-center text-[11px] font-semibold text-slate-300 bg-slate-900/90 border border-slate-800 rounded py-1 truncate px-1">
                      {m.label}
                    </div>
                    {/* Right Bar (B) */}
                    <div className="col-span-5 flex items-center justify-start gap-2">
                      <div className="flex-1 h-6 bg-slate-900 rounded-r overflow-hidden flex justify-start">
                        <div
                          className={`h-full transition-all duration-500 ${bWins ? 'bg-emerald-500/80' : 'bg-rose-500/70'}`}
                          style={{ width: `${wb}%` }}
                        />
                      </div>
                      <span className="font-mono text-xs text-slate-200 w-16">
                        {vb !== null && vb !== undefined ? `${Number(vb).toFixed(1)}${m.unit}` : 'N/A'}
                      </span>
                    </div>
                  </div>
                )
              })}
            </div>
          </div>

          {/* Normalized Performance Chart & AI Insights */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            <div className="lg:col-span-7 ss-card p-4">
              <h3 className="text-sm font-semibold text-white mb-2">Relative Return Comparison ({period.toUpperCase()}, %)</h3>
              <div className="h-[260px]">
                <ResponsiveContainer>
                  <LineChart data={data.performance_series || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} tickFormatter={(d) => d.slice(2, 7)} />
                    <YAxis tick={{ fill: '#64748b', fontSize: 10 }} tickFormatter={(v) => `${v}%`} />
                    <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155', fontSize: 12 }} />
                    <Legend />
                    <Line type="monotone" dataKey={a.short_symbol} stroke="#10b981" strokeWidth={2} dot={false} />
                    <Line type="monotone" dataKey={b.short_symbol} stroke="#38bdf8" strokeWidth={2} dot={false} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
            <div className="lg:col-span-5 ss-card p-4 space-y-2.5">
              <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                <Sparkles className="w-4 h-4 text-cyan-400" /> AI-Generated Comparison Insights
              </h3>
              {(data.ai_insights || []).map((ins: string, i: number) => (
                <div
                  key={i}
                  className="p-2.5 rounded-lg bg-slate-900/80 border border-slate-800 text-xs text-slate-200 leading-relaxed"
                  dangerouslySetInnerHTML={{ __html: ins.replace(/\*\*(.*?)\*\*/g, '<strong class="text-white">$1</strong>') }}
                />
              ))}
            </div>
          </div>

          {/* Sector Peer Matrix Table (Image 7 bottom table!) */}
          <div className="ss-card p-4 overflow-x-auto">
            <h3 className="text-sm font-semibold text-white mb-3">Sector Peer Comparison Matrix — {a.sector}</h3>
            <table className="w-full text-xs">
              <thead>
                <tr className="text-slate-400 border-b border-slate-800 text-right">
                  <th className="py-2 text-left">Company</th>
                  <th className="py-2">Price</th>
                  <th className="py-2">Day %</th>
                  <th className="py-2">P/E</th>
                  <th className="py-2">P/B</th>
                  <th className="py-2">ROE %</th>
                  <th className="py-2">Rev Gr %</th>
                  <th className="py-2">Net Mgn %</th>
                  <th className="py-2">D/E</th>
                </tr>
              </thead>
              <tbody className="font-mono">
                {(data.peer_matrix || []).map((p: any) => (
                  <tr key={p.symbol} className="border-b border-slate-800/60 hover:bg-slate-800/40 text-right">
                    <td className="py-2 text-left font-sans font-semibold text-white">{p.short_symbol} <span className="text-slate-500 font-normal ml-1">{p.name.slice(0, 22)}</span></td>
                    <td className="py-2">{formatINR(p.last_price)}</td>
                    <td className={`py-2 ${(p.day_change_pct || 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>{formatPct(p.day_change_pct)}</td>
                    <td className="py-2">{p.pe_ratio?.toFixed(1) ?? 'N/A'}</td>
                    <td className="py-2">{p.pb_ratio?.toFixed(1) ?? 'N/A'}</td>
                    <td className="py-2 text-cyan-300">{p.roe?.toFixed(1) ?? 'N/A'}</td>
                    <td className="py-2">{p.revenue_growth?.toFixed(1) ?? 'N/A'}</td>
                    <td className="py-2">{p.net_profit_margin?.toFixed(1) ?? 'N/A'}</td>
                    <td className="py-2">{p.debt_to_equity?.toFixed(2) ?? 'N/A'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  )
}
