import React, { useEffect, useState } from 'react'
import {
  ResponsiveContainer, AreaChart, Area, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid,
} from 'recharts'
import { FileText, Download, Loader2, Sparkles, Clock } from 'lucide-react'
import { api } from '../lib/api'
import { formatINR } from '../lib/format'

interface Props {
  selectedSymbol: string
  onSelectSymbol?: (sym: string) => void
  overview?: any
}

const QUICK_PICKS = ['RELIANCE.NS', 'TCS.NS', 'INFY.NS', 'HDFCBANK.NS', 'ICICIBANK.NS', 'SBIN.NS', 'BHARTIARTL.NS', 'ITC.NS', 'LT.NS', 'ETERNAL.NS']

export const Reports: React.FC<Props> = ({ selectedSymbol, onSelectSymbol, overview }) => {
  const [report, setReport] = useState<any>(null)
  const [history, setHistory] = useState<any[]>([])
  const [generating, setGenerating] = useState(false)
  const stocks = overview?.stocks || []

  const loadHistory = () => api.listReports().then(setHistory).catch(() => {})

  useEffect(() => {
    loadHistory()
  }, [])

  const generate = async () => {
    setGenerating(true)
    try {
      const r = await api.generateReport(selectedSymbol, true)
      setReport(r)
      loadHistory()
    } finally {
      setGenerating(false)
    }
  }

  return (
    <div className="space-y-4">
      {/* Inline Company Selector Bar — switch directly inside Reports */}
      <div className="no-print ss-card p-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">Select Company:</span>
          <select
            value={selectedSymbol}
            onChange={(e) => onSelectSymbol?.(e.target.value)}
            className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs font-semibold text-white focus:outline-none focus:border-blue-500 min-w-[230px]"
          >
            {stocks.length > 0
              ? stocks.map((s: any) => (
                  <option key={s.symbol} value={s.symbol}>
                    {s.short_symbol} — {s.name} ({formatINR(s.last_price, 0)})
                  </option>
                ))
              : QUICK_PICKS.map((sym) => (
                  <option key={sym} value={sym}>{sym.replace('.NS', '')}</option>
                ))}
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

      <div className="no-print ss-card p-4 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-lg font-bold text-white flex items-center gap-2">
            <FileText className="w-5 h-5 text-cyan-400" /> AI-Generated Equity Research Reports
          </h1>
          <p className="text-xs text-slate-400">Generate institutional PDF research reports with charts, fundamentals, technicals, news sentiment, risks, peer comparison &amp; ML forecast.</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={generate}
            disabled={generating}
            className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold flex items-center gap-2 disabled:opacity-60"
          >
            {generating ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
            Generate Report for {selectedSymbol.replace('.NS', '')}
          </button>
          {report?.pdf_url && (
            <a
              href={report.pdf_url}
              target="_blank"
              rel="noreferrer"
              className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold flex items-center gap-1.5"
            >
              <Download className="w-4 h-4" /> Download PDF
            </a>
          )}
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        {/* Saved Reports List */}
        <aside className="no-print lg:col-span-3 ss-card p-3 space-y-2 max-h-[820px] overflow-y-auto">
          <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider px-1">Recent Reports</h3>
          {history.map((h) => (
            <div key={h.id} className="p-2.5 rounded-lg bg-slate-900/70 border border-slate-800 hover:border-blue-500/40 transition">
              <button onClick={() => api.getReport(h.id).then(setReport)} className="text-left w-full">
                <div className="text-xs font-semibold text-white line-clamp-1">{h.title}</div>
                <div className="text-[10px] text-slate-400 flex items-center gap-1 mt-1">
                  <Clock className="w-3 h-3" /> {h.generated_at?.slice(0, 16).replace('T', ' ')}
                </div>
              </button>
              <a href={h.pdf_url} target="_blank" rel="noreferrer" className="text-[10px] text-emerald-400 hover:underline inline-flex items-center gap-1 mt-1">
                <Download className="w-3 h-3" /> PDF
              </a>
            </div>
          ))}
          {!history.length && <div className="text-xs text-slate-500 px-1 py-4">No reports generated yet.</div>}
        </aside>

        {/* Institutional Light/Paper Report Preview (Image 9!) */}
        <section className="lg:col-span-9 min-w-0">
          {!report ? (
            <div className="ss-card p-16 text-center space-y-3">
              <FileText className="w-10 h-10 text-slate-600 mx-auto" />
              <div className="text-slate-300 font-semibold">Click &ldquo;Generate Report for {selectedSymbol.replace('.NS', '')}&rdquo; to build a full institutional PDF report.</div>
              <div className="text-xs text-slate-500">Includes Overview, Financials, Ratios, Technicals, News Sentiment, Risks, Peer Comparison &amp; ML Forecast.</div>
            </div>
          ) : (
            <div className="bg-white text-slate-900 rounded-xl shadow-2xl overflow-hidden border border-slate-300">
              {/* Institutional Blue Header Banner (Image 9!) */}
              <div className="bg-[#1d6fa5] text-white px-6 py-4 flex flex-wrap items-center justify-between gap-4">
                <div>
                  <h2 className="text-xl font-bold">{report.short_symbol}:NSE ({report.company_name})</h2>
                  <p className="text-xs text-blue-100 mt-0.5">{report.sector} | {report.industry} | CMP: {formatINR(report.last_price)}</p>
                </div>
                <div className="text-right">
                  <div className="text-[11px] text-blue-100">StockSense AI</div>
                  <div className="text-sm font-bold">Detailed Stock Report</div>
                  <div className="text-[10px] text-blue-100">Report Date: {report.generated_at?.slice(0, 10)}</div>
                </div>
              </div>

              <div className="p-6 space-y-6 text-sm">
                {/* Side-by-side Price & Share Volume Charts (Image 9!) */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="border border-slate-200 rounded-lg p-3">
                    <div className="text-xs font-bold text-slate-700 mb-2">Adjusted Closing Price (₹)</div>
                    <div className="h-44">
                      <ResponsiveContainer>
                        <AreaChart data={report.price_series || []}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                          <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 9 }} tickFormatter={(d) => d.slice(2, 7)} />
                          <YAxis domain={['auto', 'auto']} tick={{ fill: '#64748b', fontSize: 9 }} />
                          <Tooltip />
                          <Area type="monotone" dataKey="close" stroke="#1d6fa5" fill="#1d6fa5" fillOpacity={0.12} strokeWidth={1.6} />
                        </AreaChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                  <div className="border border-slate-200 rounded-lg p-3">
                    <div className="text-xs font-bold text-slate-700 mb-2">Share Volume</div>
                    <div className="h-44">
                      <ResponsiveContainer>
                        <BarChart data={(report.price_series || []).slice(-90)}>
                          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                          <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 9 }} tickFormatter={(d) => d.slice(5)} />
                          <YAxis tick={{ fill: '#64748b', fontSize: 9 }} tickFormatter={(v) => `${(v / 1e6).toFixed(1)}M`} />
                          <Tooltip />
                          <Bar dataKey="volume" fill="#4f9da6" />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                  </div>
                </div>

                {/* Relative Returns Table */}
                <div>
                  <h3 className="text-sm font-bold text-[#1d6fa5] border-b border-slate-200 pb-1 mb-2">Relative Returns (1Y vs NIFTY 50)</h3>
                  <table className="w-full text-xs border border-slate-200">
                    <thead className="bg-slate-100 text-slate-700">
                      <tr>
                        <th className="py-2 px-3 text-left">Security</th>
                        <th className="py-2 px-3 text-right">Capital Gain</th>
                        <th className="py-2 px-3 text-right">Dividend Return</th>
                        <th className="py-2 px-3 text-right">Total Return</th>
                      </tr>
                    </thead>
                    <tbody className="font-mono">
                      {(report.relative_returns || []).map((r: any) => (
                        <tr key={r.security} className="border-t border-slate-200">
                          <td className="py-2 px-3 font-sans font-semibold text-slate-800">{r.security}</td>
                          <td className={`py-2 px-3 text-right ${r.capital_gain >= 0 ? 'text-emerald-700' : 'text-rose-700'}`}>{r.capital_gain > 0 ? '+' : ''}{r.capital_gain}%</td>
                          <td className="py-2 px-3 text-right text-slate-600">{r.dividend_return}%</td>
                          <td className={`py-2 px-3 text-right font-bold ${r.total_return >= 0 ? 'text-emerald-700' : 'text-rose-700'}`}>{r.total_return > 0 ? '+' : ''}{r.total_return}%</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Company Overview */}
                <div>
                  <h3 className="text-sm font-bold text-[#1d6fa5] border-b border-slate-200 pb-1 mb-2">Company Overview</h3>
                  <p className="text-xs text-slate-700 leading-relaxed">{report.company_overview}</p>
                </div>

                {/* Fundamental & Technical Side-by-Side */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <h3 className="text-sm font-bold text-[#1d6fa5] border-b border-slate-200 pb-1 mb-2">
                      Fundamental Analysis ({report.fundamental_analysis?.sector_score}/100)
                    </h3>
                    <p className="text-xs text-slate-700 leading-relaxed">{report.fundamental_analysis?.ai_explanation}</p>
                  </div>
                  <div>
                    <h3 className="text-sm font-bold text-[#1d6fa5] border-b border-slate-200 pb-1 mb-2">
                      Technical Analysis ({report.technical_analysis?.overall_signal})
                    </h3>
                    <p className="text-xs text-slate-700 leading-relaxed">
                      RSI(14): <strong>{report.technical_analysis?.rsi_14}</strong> | MACD: <strong>{report.technical_analysis?.macd}</strong> |
                      SMA 20/50/200: <strong>{report.technical_analysis?.sma_20} / {report.technical_analysis?.sma_50} / {report.technical_analysis?.sma_200}</strong> |
                      20D Volatility: <strong>{report.technical_analysis?.volatility_20d}%</strong>.
                      Regime: <strong>{report.technical_analysis?.crossover}</strong>.
                    </p>
                  </div>
                </div>

                {/* Risks & ML Forecast */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <h3 className="text-sm font-bold text-[#1d6fa5] border-b border-slate-200 pb-1 mb-2">Risk Analysis</h3>
                    <ul className="list-disc ml-4 text-xs text-slate-700 space-y-1">
                      {(report.risk_analysis || []).map((rk: string, i: number) => <li key={i}>{rk}</li>)}
                    </ul>
                  </div>
                  {report.ml_forecast && (
                    <div className="bg-slate-50 border border-slate-200 rounded-lg p-3">
                      <h3 className="text-xs font-bold text-[#1d6fa5] mb-1">Illustrative ML Forecast ({report.ml_forecast.horizon_days}D — {report.ml_forecast.best_model})</h3>
                      <p className="text-xs text-slate-700">
                        Current: <strong>{formatINR(report.ml_forecast.current_price)}</strong> → Predicted: <strong>{formatINR(report.ml_forecast.predicted_price)} ({report.ml_forecast.return_pct > 0 ? '+' : ''}{report.ml_forecast.return_pct}%)</strong><br />
                        Scenario: <strong>{report.ml_forecast.direction}</strong> | 80% Band: <strong>{formatINR(report.ml_forecast.interval?.low, 0)} – {formatINR(report.ml_forecast.interval?.high, 0)}</strong>
                      </p>
                    </div>
                  )}
                </div>

                {/* Conclusion & Disclaimer */}
                <div>
                  <h3 className="text-sm font-bold text-[#1d6fa5] border-b border-slate-200 pb-1 mb-2">Conclusion</h3>
                  <p className="text-xs text-slate-800 leading-relaxed">{report.conclusion}</p>
                </div>

                <div className="border-t border-slate-200 pt-3 text-[10px] text-slate-500">
                  <strong>Source:</strong> {report.data_source} | <strong>Generated:</strong> {report.generated_at}<br />
                  {report.disclaimer}
                </div>
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  )
}
