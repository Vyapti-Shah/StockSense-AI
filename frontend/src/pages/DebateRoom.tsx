import React, { useEffect, useRef, useState } from 'react'
import {
  TrendingUp, TrendingDown, Scale, Sparkles, Star, ShieldAlert, CheckCircle2, AlertTriangle,
  Database, Workflow, Play, Loader2, Clock,
} from 'lucide-react'
import { api } from '../lib/api'
import { formatINR, formatPct } from '../lib/format'

interface Props {
  selectedSymbol: string
  onSelectSymbol: (sym: string) => void
  overview: any
}

const PRESETS = ['TCS.NS', 'RELIANCE.NS', 'INFY.NS', 'HDFCBANK.NS', 'ICICIBANK.NS', 'ETERNAL.NS']

const StarRating: React.FC<{ value: number; color: string }> = ({ value, color }) => (
  <div className="flex items-center gap-0.5">
    {[1, 2, 3, 4, 5].map((i) => (
      <Star
        key={i}
        className={`w-3.5 h-3.5 ${i <= Math.round(value) ? color : 'text-slate-600'}`}
        fill={i <= Math.round(value) ? 'currentColor' : 'none'}
      />
    ))}
    <span className="text-[11px] font-mono text-slate-300 ml-1">{value.toFixed(1)}</span>
  </div>
)

export const DebateRoom: React.FC<Props> = ({ selectedSymbol, onSelectSymbol, overview }) => {
  const [symbol, setSymbol] = useState(selectedSymbol || 'TCS.NS')
  const [focus, setFocus] = useState('')
  const [debate, setDebate] = useState<any>(null)
  const [history, setHistory] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const stocks = overview?.stocks || []

  const launch = async (target = symbol, customFocus = focus) => {
    setLoading(true)
    try {
      const res = await api.runDebate({ symbol: target, custom_focus: customFocus, rounds: 2 })
      setDebate(res)
      onSelectSymbol(target)
      api.listDebates().then(setHistory).catch(() => {})
    } finally {
      setLoading(false)
    }
  }

  const didInitRef = useRef(false)

  useEffect(() => {
    if (didInitRef.current) return
    didInitRef.current = true
    launch(selectedSymbol || 'TCS.NS', '')
    api.listDebates().then(setHistory).catch(() => {})
  }, [])

  const bull = debate?.bull_agent
  const bear = debate?.bear_agent
  const judge = debate?.judge_agent

  return (
    <div className="space-y-5">
      {/* Control Bar */}
      <div className="ss-card p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5 flex-1 min-w-[260px]">
          <Scale className="w-5 h-5 text-cyan-400 shrink-0" />
          <select
            value={symbol}
            onChange={(e) => setSymbol(e.target.value)}
            className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs font-semibold text-white"
          >
            {stocks.length > 0
              ? stocks.map((s: any) => (
                  <option key={s.symbol} value={s.symbol}>{s.short_symbol} — {s.name}</option>
                ))
              : PRESETS.map((p) => <option key={p} value={p}>{p.replace('.NS', '')}</option>)}
          </select>
          <input
            value={focus}
            onChange={(e) => setFocus(e.target.value)}
            placeholder="Optional focus (e.g. AI growth vs IT spending slowdown)..."
            className="flex-1 min-w-[200px] px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-cyan-500"
          />
          <button
            onClick={() => launch(symbol, focus)}
            disabled={loading}
            className="px-4 py-2 rounded-lg bg-gradient-to-r from-emerald-500 via-cyan-500 to-orange-500 text-slate-950 font-extrabold text-xs flex items-center gap-1.5 shadow-lg hover:opacity-90 transition disabled:opacity-60"
          >
            {loading ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
            Start Debate
          </button>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {PRESETS.map((p) => (
            <button
              key={p}
              onClick={() => { setSymbol(p); launch(p, '') }}
              className={`px-2.5 py-1 rounded-full text-[11px] font-semibold border transition ${
                symbol === p
                  ? 'bg-cyan-500/20 border-cyan-400 text-cyan-200'
                  : 'bg-slate-900 border-slate-700 text-slate-400 hover:text-white'
              }`}
            >
              {p.replace('.NS', '')}
            </button>
          ))}
        </div>
      </div>

      {loading && !debate && (
        <div className="ss-card p-16 text-center text-cyan-300 text-sm">
          Orchestrating Bull Researcher, Bear Researcher &amp; Research Manager Judge via LangGraph + Qdrant RAG...
        </div>
      )}

      {debate && (
        <>
          {/* Futuristic 3-Agent Arena matching the uploaded reference image! */}
          <div
            className="rounded-2xl border border-cyan-500/30 p-5 sm:p-7 relative overflow-hidden shadow-2xl"
            style={{
              background:
                'radial-gradient(circle at 18% 55%, rgba(16, 185, 129, 0.22) 0%, transparent 42%), ' +
                'radial-gradient(circle at 82% 55%, rgba(249, 115, 22, 0.22) 0%, transparent 42%), ' +
                'radial-gradient(circle at 50% 10%, rgba(56, 189, 248, 0.2) 0%, #050914 68%)',
            }}
          >
            {/* Header badge */}
            <div className="text-center mb-5">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-slate-900/80 border border-cyan-500/30 text-[11px] text-cyan-300 font-semibold">
                <Sparkles className="w-3.5 h-3.5" /> AI Debate Room: <span className="text-white">{debate.short_symbol}</span>
                <span className="font-mono text-slate-400">· {formatINR(debate.last_price)} ({formatPct(debate.day_change_pct)})</span>
              </div>
            </div>

            {/* TOP CENTER: Research Manager / Judge Agent */}
            <div className="max-w-3xl mx-auto rounded-2xl bg-[#071426]/90 border border-cyan-400/50 shadow-[0_0_30px_rgba(34,211,238,0.18)] p-5 text-center relative z-10">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-500/15 border border-cyan-400/40 text-cyan-300 text-[11px] font-bold uppercase tracking-wider mb-2">
                <Scale className="w-3.5 h-3.5" /> Research Manager · Judge Agent
              </div>
              <h2 className="text-xl sm:text-2xl font-extrabold text-white tracking-tight">
                {judge.verdict}
              </h2>
              <p
                className="text-xs sm:text-sm text-slate-200 mt-2 leading-relaxed"
                dangerouslySetInnerHTML={{
                  __html: judge.summary.replace(/\*\*(.*?)\*\*/g, '<strong class="text-white">$1</strong>'),
                }}
              />

              {/* Balance meter */}
              <div className="mt-4 max-w-md mx-auto">
                <div className="flex justify-between text-[11px] font-mono mb-1">
                  <span className="text-emerald-400 font-bold">BULL {judge.bull_share_pct}%</span>
                  <span className="text-slate-400">{judge.verified_claims_count} Verified · {judge.caveated_claims_count} Caveated</span>
                  <span className="text-orange-400 font-bold">BEAR {judge.bear_share_pct}%</span>
                </div>
                <div className="h-2.5 rounded-full overflow-hidden flex bg-slate-800">
                  <div className="bg-gradient-to-r from-emerald-500 to-cyan-400 transition-all duration-700" style={{ width: `${judge.bull_share_pct}%` }} />
                  <div className="bg-gradient-to-r from-orange-500 to-rose-500 transition-all duration-700" style={{ width: `${judge.bear_share_pct}%` }} />
                </div>
              </div>
            </div>

            {/* Neon SVG Intertwining Energy Streams */}
            <div className="hidden md:block relative h-12 -my-1 pointer-events-none">
              <svg viewBox="0 0 800 60" className="w-full h-full" preserveAspectRatio="none">
                <path d="M180 58 C 280 10, 520 10, 620 58" fill="none" stroke="url(#bullBearGrad)" strokeWidth="2.5" strokeOpacity="0.65" />
                <path d="M400 0 L 400 28" fill="none" stroke="#22d3ee" strokeWidth="2" strokeDasharray="4 4" strokeOpacity="0.8" />
                <path d="M180 58 C 320 0, 390 25, 400 28" fill="none" stroke="#10b981" strokeWidth="2" strokeOpacity="0.8" />
                <path d="M620 58 C 480 0, 410 25, 400 28" fill="none" stroke="#f97316" strokeWidth="2" strokeOpacity="0.8" />
                <defs>
                  <linearGradient id="bullBearGrad" x1="0" y1="0" x2="1" y2="0">
                    <stop offset="0%" stopColor="#10b981" />
                    <stop offset="50%" stopColor="#38bdf8" />
                    <stop offset="100%" stopColor="#f97316" />
                  </linearGradient>
                </defs>
              </svg>
            </div>

            {/* TWIN ARENA: Bull Researcher (Left) vs Bear Researcher (Right) */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-5 mt-3 lg:mt-0 relative z-10">
              {/* Bull Researcher */}
              <div className="rounded-2xl bg-[#061816]/90 border border-emerald-500/45 shadow-[0_0_26px_rgba(16,185,129,0.16)] p-5 space-y-4">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <div className="w-10 h-10 rounded-xl bg-emerald-500/20 border border-emerald-400/50 flex items-center justify-center">
                      <TrendingUp className="w-5 h-5 text-emerald-300" />
                    </div>
                    <div>
                      <h3 className="text-base font-extrabold text-emerald-300">Bull Researcher</h3>
                      <div className="text-[11px] text-slate-400">Constructive Upside Thesis</div>
                    </div>
                  </div>
                  <div className="text-right font-mono">
                    <div className="text-2xl font-extrabold text-emerald-400">{bull.score}</div>
                    <div className="text-[10px] text-emerald-300/70">/ 100</div>
                  </div>
                </div>

                {/* Research Report Card (Emerald — matching reference bottom left!) */}
                <div className="rounded-xl bg-[#04100f] border border-emerald-500/40 p-3.5 space-y-2.5">
                  <div className="flex items-center justify-between border-b border-emerald-900/50 pb-1.5">
                    <span className="text-[11px] font-bold text-emerald-300 uppercase tracking-wider">Research Report Card</span>
                    <StarRating value={bull.report_card.buy_signals_stars} color="text-emerald-400" />
                  </div>
                  {bull.report_card.bars.map((b: any) => (
                    <div key={b.label} className="space-y-1">
                      <div className="flex justify-between text-[11px] text-slate-300">
                        <span>{b.label}</span>
                        <span className="font-mono text-emerald-300">{b.display}</span>
                      </div>
                      <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                        <div className="h-full rounded-full bg-gradient-to-r from-emerald-500 to-cyan-400" style={{ width: `${b.value}%` }} />
                      </div>
                    </div>
                  ))}
                </div>

                <div className="space-y-2.5">
                  {bull.claims.map((c: any) => (
                    <div key={c.id} className="rounded-xl bg-slate-950/70 border border-emerald-900/60 p-3">
                      <div className="flex items-center justify-between gap-2 mb-1">
                        <span className="text-xs font-bold text-white">{c.title}</span>
                        <span className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 font-mono text-[10px] shrink-0">{c.metric}</span>
                      </div>
                      <p className="text-xs text-slate-300 leading-relaxed">{c.evidence}</p>
                    </div>
                  ))}
                </div>
              </div>

              {/* Bear Researcher */}
              <div className="rounded-2xl bg-[#1a0d0b]/90 border border-orange-500/45 shadow-[0_0_26px_rgba(249,115,22,0.16)] p-5 space-y-4">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2.5">
                    <div className="w-10 h-10 rounded-xl bg-orange-500/20 border border-orange-400/50 flex items-center justify-center">
                      <TrendingDown className="w-5 h-5 text-orange-300" />
                    </div>
                    <div>
                      <h3 className="text-base font-extrabold text-orange-300">Bear Researcher</h3>
                      <div className="text-[11px] text-slate-400">Downside Risk Case</div>
                    </div>
                  </div>
                  <div className="text-right font-mono">
                    <div className="text-2xl font-extrabold text-orange-400">{bear.score}</div>
                    <div className="text-[10px] text-orange-300/70">/ 100</div>
                  </div>
                </div>

                {/* Research Report Card (Orange/Coral — matching reference bottom right!) */}
                <div className="rounded-xl bg-[#120807] border border-orange-500/40 p-3.5 space-y-2.5">
                  <div className="flex items-center justify-between border-b border-orange-900/50 pb-1.5">
                    <span className="text-[11px] font-bold text-orange-300 uppercase tracking-wider">Research Report Card</span>
                    <StarRating value={bear.report_card.sell_signals_stars} color="text-orange-400" />
                  </div>
                  {bear.report_card.bars.map((b: any) => (
                    <div key={b.label} className="space-y-1">
                      <div className="flex justify-between text-[11px] text-slate-300">
                        <span>{b.label}</span>
                        <span className="font-mono text-orange-300">{b.display}</span>
                      </div>
                      <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                        <div className="h-full rounded-full bg-gradient-to-r from-orange-500 to-rose-500" style={{ width: `${b.value}%` }} />
                      </div>
                    </div>
                  ))}
                </div>

                <div className="space-y-2.5">
                  {bear.claims.map((c: any) => (
                    <div key={c.id} className="rounded-xl bg-slate-950/70 border border-orange-900/60 p-3">
                      <div className="flex items-center justify-between gap-2 mb-1">
                        <span className="text-xs font-bold text-white">{c.title}</span>
                        <span className="px-2 py-0.5 rounded bg-orange-500/15 text-orange-300 font-mono text-[10px] shrink-0">{c.metric}</span>
                      </div>
                      <p className="text-xs text-slate-300 leading-relaxed">{c.evidence}</p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Round 2: Cross-Examination / Rebuttal Round */}
          {debate.rebuttals?.length > 0 && (
            <div className="ss-card p-5 space-y-3">
              <h3 className="text-sm font-bold text-white flex items-center gap-2">
                <ShieldAlert className="w-4 h-4 text-cyan-400" /> Round 2 — Direct Cross-Examination &amp; Rebuttals
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {debate.rebuttals.map((rb: any, idx: number) => {
                  const isBull = rb.speaker.includes('Bull')
                  return (
                    <div
                      key={idx}
                      className={`p-4 rounded-xl border ${isBull ? 'bg-emerald-500/5 border-emerald-500/30' : 'bg-orange-500/5 border-orange-500/30'}`}
                    >
                      <div className="text-[11px] font-bold uppercase tracking-wider mb-1 flex items-center justify-between">
                        <span className={isBull ? 'text-emerald-400' : 'text-orange-400'}>{rb.speaker}</span>
                        <span className="text-slate-400 font-normal normal-case">Countering: {rb.counters}</span>
                      </div>
                      <p className="text-xs text-slate-200 leading-relaxed">{rb.statement}</p>
                    </div>
                  )
                })}
              </div>
            </div>
          )}

          {/* Judge Claim Audit Table + Watch Items */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
            <div className="lg:col-span-8 ss-card p-4 overflow-x-auto">
              <h3 className="text-sm font-bold text-white mb-3 flex items-center gap-2">
                <Scale className="w-4 h-4 text-cyan-400" /> Judge Agent — Evidence &amp; Unsupported Claim Audit
              </h3>
              <table className="w-full text-xs">
                <thead>
                  <tr className="text-slate-400 border-b border-slate-800 text-left">
                    <th className="py-2 pr-2">Agent</th>
                    <th className="py-2 pr-2">Claim</th>
                    <th className="py-2 pr-2">Metric</th>
                    <th className="py-2 pr-2">Verification</th>
                    <th className="py-2">Judge Note</th>
                  </tr>
                </thead>
                <tbody>
                  {(judge.audit_table || []).map((row: any, i: number) => (
                    <tr key={i} className="border-b border-slate-800/60">
                      <td className="py-2 pr-2 font-bold">
                        <span className={row.agent === 'Bull' ? 'text-emerald-400' : 'text-orange-400'}>{row.agent}</span>
                      </td>
                      <td className="py-2 pr-2 font-medium text-slate-200">{row.claim}</td>
                      <td className="py-2 pr-2 font-mono text-slate-300 whitespace-nowrap">{row.metric}</td>
                      <td className="py-2 pr-2 whitespace-nowrap">
                        {row.status === 'Verified by Data' ? (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 text-[10px] font-semibold">
                            <CheckCircle2 className="w-3 h-3" /> Verified
                          </span>
                        ) : (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-300 text-[10px] font-semibold">
                            <AlertTriangle className="w-3 h-3" /> {row.status}
                          </span>
                        )}
                      </td>
                      <td className="py-2 text-slate-400 text-[11px]">{row.note}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <aside className="lg:col-span-4 space-y-4">
              <div className="ss-card p-4 space-y-2">
                <h3 className="text-xs font-bold uppercase tracking-wider text-cyan-300">Key Research Watch Items</h3>
                {(judge.watch_items || []).map((w: string, i: number) => (
                  <div key={i} className="text-xs text-slate-200 p-2 rounded-lg bg-slate-900/70 border border-slate-800">
                    {i + 1}. {w}
                  </div>
                ))}
              </div>

              <div className="ss-card p-4 space-y-2">
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center gap-1.5">
                  <Workflow className="w-3.5 h-3.5 text-cyan-400" /> LangGraph Execution Trace
                </h3>
                {(debate.graph_trace || []).map((step: any, i: number) => (
                  <div key={i} className="text-[11px] flex items-center justify-between gap-2 py-1 border-b border-slate-800/60 last:border-0">
                    <div>
                      <span className="font-mono text-cyan-300">{step.node}</span>
                      <div className="text-[10px] text-slate-500">{step.summary}</div>
                    </div>
                    <span className="font-mono text-[10px] text-slate-400 shrink-0">{step.duration_ms}ms</span>
                  </div>
                ))}
              </div>

              <div className="ss-card p-4 space-y-1.5">
                <h3 className="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center gap-1.5">
                  <Database className="w-3.5 h-3.5 text-emerald-400" /> Qdrant RAG Sources ({debate.rag_sources?.length || 0})
                </h3>
                {(debate.rag_sources || []).map((s: any, i: number) => (
                  <div key={i} className="text-[11px] text-slate-300 truncate">• {s.title} <span className="text-slate-500">({s.score})</span></div>
                ))}
              </div>
            </aside>
          </div>

          {/* Saved Debate History */}
          {history.length > 0 && (
            <div className="ss-card p-4">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-2 flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5" /> Recent Debates
              </h3>
              <div className="flex flex-wrap gap-2">
                {history.slice(0, 8).map((h) => (
                  <button
                    key={h.id}
                    onClick={() => api.getDebate(h.id).then(setDebate)}
                    className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 hover:border-cyan-500/40 text-xs flex items-center gap-2"
                  >
                    <span className="font-bold text-white">{h.short_symbol}</span>
                    <span className="font-mono text-emerald-400">{h.bull_score}</span>
                    <span className="text-slate-500">vs</span>
                    <span className="font-mono text-orange-400">{h.bear_score}</span>
                  </button>
                ))}
              </div>
            </div>
          )}

          <div className="text-center text-[11px] text-slate-500">{debate.disclaimer}</div>
        </>
      )}
    </div>
  )
}
