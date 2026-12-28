import React, { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Filter, Sparkles, Search } from 'lucide-react'
import { api } from '../lib/api'
import { useWorkspace } from '../context/WorkspaceContext'
import { formatINR, formatPct } from '../lib/format'

interface Props {
  onSelectSymbol: (sym: string) => void
}

const EXAMPLES = [
  'IT companies with ROE above 20% and low debt',
  'Show undervalued banking stocks with P/E below 22',
  'Find companies with revenue growth above 10%, low debt and ROE above 15%',
  'High dividend stocks with low beta below 1.0',
]

export const Screener: React.FC<Props> = ({ onSelectSymbol }) => {
  const { state: ws, updateWorkspace } = useWorkspace()
  const [query, setQuery] = useState(ws.screener_query || EXAMPLES[0])
  const [result, setResult] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const run = async (q = query) => {
    setLoading(true)
    updateWorkspace({ screener_query: q })
    try {
      const r = await api.runScreener(q)
      setResult(r)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (ws.screener_query) {
      setQuery(ws.screener_query)
      api.runScreener(ws.screener_query).then(setResult).catch(() => {})
    }
  }, [ws.screener_query])

  return (
    <div className="space-y-4">
      <div className="ss-card p-5 space-y-3">
        <div>
          <h1 className="text-lg font-bold text-white flex items-center gap-2">
            <Filter className="w-5 h-5 text-cyan-400" /> Natural Language Stock Screener
          </h1>
          <p className="text-xs text-slate-400">Type investment criteria in plain English — StockSense AI translates your prompt into structured fundamental filters.</p>
        </div>

        <form onSubmit={(e) => { e.preventDefault(); run() }} className="flex flex-wrap gap-2">
          <div className="relative flex-1 min-w-[260px]">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Find companies with revenue growth above 15%, low debt and ROE above 18%..."
              className="w-full pl-9 pr-3 py-2.5 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white focus:outline-none focus:border-blue-500"
            />
          </div>
          <button type="submit" disabled={loading} className="px-5 py-2.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-sm font-semibold flex items-center gap-2">
            <Sparkles className="w-4 h-4" /> Screen Stocks
          </button>
        </form>

        <div className="flex flex-wrap gap-2">
          {EXAMPLES.map((ex) => (
            <button key={ex} onClick={() => { setQuery(ex); run(ex) }} className="px-3 py-1 rounded-full bg-slate-900 border border-slate-700 hover:border-cyan-500/50 text-[11px] text-slate-300">
              {ex}
            </button>
          ))}
        </div>
      </div>

      {result && (
        <div className="ss-card p-4 space-y-3 overflow-x-auto">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="text-xs text-slate-300">{result.explanation}</div>
            <div className="flex flex-wrap gap-1.5">
              {(result.parsed_filters || []).map((f: any, i: number) => (
                <span key={i} className="px-2 py-0.5 rounded bg-cyan-500/15 border border-cyan-500/30 text-cyan-300 text-[11px] font-mono">
                  {f.label} {f.op} {f.value}
                </span>
              ))}
            </div>
          </div>

          <table className="w-full text-xs">
            <thead>
              <tr className="text-slate-400 border-b border-slate-800 text-right">
                <th className="py-2 text-left">Company</th>
                <th className="py-2 text-left">Sector</th>
                <th className="py-2">Price</th>
                <th className="py-2">Day %</th>
                <th className="py-2">P/E</th>
                <th className="py-2">ROE %</th>
                <th className="py-2">Rev Gr %</th>
                <th className="py-2">D/E</th>
                <th className="py-2">Div Yield</th>
              </tr>
            </thead>
            <tbody className="font-mono">
              {(result.results || []).map((r: any) => (
                <tr
                  key={r.symbol}
                  onClick={() => { onSelectSymbol(r.symbol); navigate('/analysis') }}
                  className="border-b border-slate-800/60 hover:bg-slate-800/50 cursor-pointer text-right"
                >
                  <td className="py-2 text-left font-sans font-semibold text-white max-w-[220px] truncate">{r.short_symbol} <span className="text-slate-500 font-normal ml-1">{r.name}</span></td>
                  <td className="py-2 text-left font-sans text-slate-400">{r.sector}</td>
                  <td className="py-2">{formatINR(r.last_price)}</td>
                  <td className={`py-2 ${(r.day_change_pct || 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>{formatPct(r.day_change_pct)}</td>
                  <td className="py-2">{r.pe_ratio?.toFixed(1) ?? 'N/A'}</td>
                  <td className="py-2 text-emerald-400">{r.roe?.toFixed(1) ?? 'N/A'}%</td>
                  <td className="py-2 text-cyan-300">{r.revenue_growth?.toFixed(1) ?? 'N/A'}%</td>
                  <td className="py-2">{r.debt_to_equity?.toFixed(2) ?? 'N/A'}</td>
                  <td className="py-2">{r.dividend_yield?.toFixed(2) ?? 'N/A'}%</td>
                </tr>
              ))}
            </tbody>
          </table>
          {!result.results?.length && (
            <div className="py-8 text-center text-slate-400 text-xs">No companies matched every strict threshold. Try relaxing a constraint.</div>
          )}
        </div>
      )}
    </div>
  )
}
