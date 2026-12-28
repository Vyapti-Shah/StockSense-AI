import React, { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  FileText, Upload, Trash2, Send, Sparkles, ChevronDown, ChevronUp, Download,
  Paperclip, X, FolderOpen, Database, BarChart3, CheckCircle2, AlertCircle,
} from 'lucide-react'
import { api } from '../lib/api'
import { useAuth } from '../context/AuthContext'
import { useWorkspace } from '../context/WorkspaceContext'
import { CandlestickChart } from '../components/CandlestickChart'
import { formatINR, formatMarketCap, formatPct } from '../lib/format'
import { Candle } from '../lib/types'

interface Props {
  selectedSymbol: string
  onSelectSymbol: (sym: string) => void
  overview: any
}

interface CopilotMsg {
  role: 'user' | 'assistant'
  content: string
  reasoning_steps?: { tool: string; detail: string; duration_ms: number }[]
  tables?: { title: string; columns: string[]; rows: any[][] }[]
  actions?: { label: string; route?: string; href?: string }[]
  citations?: { title: string; period: string; score: number; excerpt: string }[]
  showReasoning?: boolean
}

const COPILOT_PROMPTS = [
  'Find five fundamentally strong IT companies.',
  'Compare my portfolio with NIFTY 50.',
  'Which stocks in my watchlist have unusual trading volume?',
  'Explain why this stock has fallen recently.',
  'Generate a detailed report on my selected companies.',
]

function renderInlineMd(s: string) {
  return s
    .replace(/\*\*(.*?)\*\*/g, '<strong class="text-white">$1</strong>')
    .replace(/\*(.*?)\*/g, '<em class="text-slate-400">$1</em>')
    .replace(/`(.*?)`/g, '<code class="px-1 bg-slate-800 rounded text-violet-300">$1</code>')
}

export const Copilot: React.FC<Props> = ({ selectedSymbol, onSelectSymbol, overview }) => {
  const { user } = useAuth()
  const { state: ws, updateWorkspace } = useWorkspace()
  const navigate = useNavigate()
  const fileRef = useRef<HTMLInputElement>(null)
  const endRef = useRef<HTMLDivElement>(null)

  const [docs, setDocs] = useState<any[]>([])
  const [activeDoc, setActiveDoc] = useState<any>(null)
  const [uploadMeta, setUploadMeta] = useState({ doc_type: 'quarterly_report', period: 'Q4 FY26', title: '' })
  const [uploading, setUploading] = useState(false)
  const [uploadMsg, setUploadMsg] = useState('')
  const [uploadErr, setUploadErr] = useState('')

  const [stock, setStock] = useState<any>(null)
  const [candles, setCandles] = useState<Candle[]>([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [messages, setMessages] = useState<CopilotMsg[]>([
    {
      role: 'assistant',
      content:
        'Welcome to **StockSense Copilot** — an app-aware AI research assistant connected to your **screener, portfolio, watchlist, anomaly detector, PDF report engine, and private Qdrant document vault**.\n\nPick any quick prompt below, or upload an annual/quarterly PDF report to ask metric-grounded questions.',
    },
  ])

  const loadDocs = () =>
    api.listCopilotDocs().then((list) => {
      setDocs(list)
      if (!activeDoc && ws.copilot_doc_id && list.some((d: any) => d.id === ws.copilot_doc_id)) {
        api.getCopilotDoc(ws.copilot_doc_id).then(setActiveDoc).catch(() => {})
      }
    }).catch(() => {})

  useEffect(() => {
    loadDocs()
  }, [user, ws.copilot_doc_id])

  useEffect(() => {
    if (user) updateWorkspace({ copilot_doc_id: activeDoc?.id ?? null })
  }, [activeDoc, user])

  useEffect(() => {
    api.getStock(selectedSymbol).then(setStock).catch(() => {})
    api.getHistory(selectedSymbol, '6m').then((r) => setCandles(r.candles || [])).catch(() => {})
  }, [selectedSymbol])

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, sending])

  const handleUpload = async (file: File | undefined) => {
    if (!file) return
    setUploading(true)
    setUploadMsg('')
    setUploadErr('')
    try {
      const fd = new FormData()
      fd.append('file', file)
      fd.append('symbol', selectedSymbol)
      fd.append('title', uploadMeta.title || file.name.replace(/\.[^.]+$/, ''))
      fd.append('doc_type', uploadMeta.doc_type)
      fd.append('period', uploadMeta.period)
      const res = await api.uploadCopilotDoc(fd)
      setUploadMsg(`Indexed "${res.title}" (${res.chunk_count} chunks in Qdrant).`)
      setUploadMeta((m) => ({ ...m, title: '' }))
      await loadDocs()
      const full = await api.getCopilotDoc(res.id)
      setActiveDoc(full)
    } catch (e: any) {
      setUploadErr(e.message || 'Upload failed.')
    } finally {
      setUploading(false)
    }
  }

  const ask = async (text?: string) => {
    const q = (text ?? input).trim()
    if (!q || sending) return
    setInput('')
    setMessages((m) => [...m, { role: 'user', content: q }])
    setSending(true)
    try {
      const res = await api.askCopilot({
        message: q,
        active_symbol: selectedSymbol,
        selected_symbols: [selectedSymbol],
        doc_id: activeDoc?.id || null,
      })
      if (res.symbol && res.symbol.endsWith('.NS') && res.symbol !== selectedSymbol) {
        onSelectSymbol(res.symbol)
      }
      setMessages((m) => [
        ...m,
        {
          role: 'assistant',
          content: res.reply,
          reasoning_steps: res.reasoning_steps || [],
          tables: res.tables || [],
          actions: res.actions || [],
          citations: res.citations || [],
          showReasoning: false,
        },
      ])
    } catch (e: any) {
      setMessages((m) => [...m, { role: 'assistant', content: `Error: ${e.message}` }])
    } finally {
      setSending(false)
    }
  }

  const toggleReasoning = (idx: number) => {
    setMessages((prev) => prev.map((m, i) => (i === idx ? { ...m, showReasoning: !m.showReasoning } : m)))
  }

  const stocks = (overview?.stocks || []).slice(0, 6)

  return (
    /* OpenBB Copilot-inspired 3-pane financial research workspace */
    <div className="grid grid-cols-1 xl:grid-cols-12 gap-3 min-h-[calc(100vh-140px)]">
      {/* LEFT PANE: Document Vault & Connectors */}
      <aside className="xl:col-span-2 rounded-xl border border-slate-800 bg-[#0a0d14] p-3 flex flex-col gap-3">
        <div className="flex items-center justify-between">
          <div className="text-[11px] font-bold uppercase tracking-wider text-slate-300 flex items-center gap-1.5">
            <FolderOpen className="w-3.5 h-3.5 text-violet-400" /> Document Vault
          </div>
          <span className="text-[10px] font-mono text-slate-500">{docs.length}</span>
        </div>

        {/* Upload Zone */}
        <div className="rounded-lg border border-dashed border-slate-700 hover:border-violet-500/60 bg-slate-900/50 p-2.5 space-y-2 transition">
          <input
            value={uploadMeta.title}
            onChange={(e) => setUploadMeta({ ...uploadMeta, title: e.target.value })}
            placeholder="Report title (optional)"
            className="w-full px-2 py-1 rounded bg-slate-950 border border-slate-800 text-[11px] text-white"
          />
          <div className="grid grid-cols-2 gap-1">
            <select
              value={uploadMeta.doc_type}
              onChange={(e) => setUploadMeta({ ...uploadMeta, doc_type: e.target.value })}
              className="px-1.5 py-1 rounded bg-slate-950 border border-slate-800 text-[10px] text-slate-200"
            >
              <option value="annual_report">Annual</option>
              <option value="quarterly_report">Quarterly</option>
              <option value="financial_statement">Statement</option>
              <option value="transcript">Transcript</option>
            </select>
            <input
              value={uploadMeta.period}
              onChange={(e) => setUploadMeta({ ...uploadMeta, period: e.target.value })}
              placeholder="FY2026"
              className="px-1.5 py-1 rounded bg-slate-950 border border-slate-800 text-[10px] text-white"
            />
          </div>
          <button
            onClick={() => fileRef.current?.click()}
            disabled={uploading}
            className="w-full py-1.5 rounded bg-violet-600/25 border border-violet-500/40 hover:bg-violet-600/40 text-violet-200 text-[11px] font-semibold flex items-center justify-center gap-1.5"
          >
            <Upload className="w-3 h-3" /> {uploading ? 'Indexing…' : 'Upload PDF / TXT'}
          </button>
          <input
            ref={fileRef}
            type="file"
            accept=".pdf,.txt,.md,.csv"
            className="hidden"
            onChange={(e) => handleUpload(e.target.files?.[0])}
          />
          {uploadMsg && <div className="text-[10px] text-emerald-400 flex items-center gap-1"><CheckCircle2 className="w-3 h-3 shrink-0" />{uploadMsg}</div>}
          {uploadErr && <div className="text-[10px] text-rose-400 flex items-center gap-1"><AlertCircle className="w-3 h-3 shrink-0" />{uploadErr}</div>}
        </div>

        {/* Uploaded Documents List */}
        <div className="space-y-1.5 flex-1 overflow-y-auto pr-0.5 max-h-[360px]">
          {docs.map((d) => {
            const active = activeDoc?.id === d.id
            return (
              <div
                key={d.id}
                className={`rounded-lg p-2 border transition cursor-pointer group ${
                  active ? 'bg-violet-600/20 border-violet-500/50' : 'bg-slate-900/60 border-slate-800 hover:border-slate-700'
                }`}
                onClick={async () => {
                  if (active) setActiveDoc(null)
                  else {
                    const full = await api.getCopilotDoc(d.id)
                    setActiveDoc(full)
                  }
                }}
              >
                <div className="flex items-start justify-between gap-1">
                  <div className="min-w-0">
                    <div className="text-[11px] font-semibold text-white truncate flex items-center gap-1">
                      <FileText className="w-3 h-3 text-violet-400 shrink-0" /> {d.title}
                    </div>
                    <div className="text-[9px] text-slate-400 font-mono mt-0.5">
                      {d.short_symbol} · {d.period} · {d.chunk_count}ch
                    </div>
                  </div>
                  <button
                    onClick={async (e) => {
                      e.stopPropagation()
                      await api.deleteCopilotDoc(d.id)
                      if (activeDoc?.id === d.id) setActiveDoc(null)
                      loadDocs()
                    }}
                    className="opacity-0 group-hover:opacity-100 text-slate-500 hover:text-rose-400"
                  >
                    <Trash2 className="w-3 h-3" />
                  </button>
                </div>
              </div>
            )
          })}
          {!docs.length && (
            <div className="text-[10px] text-slate-500 p-2 leading-relaxed">
              No uploaded filings yet. Upload any annual report, quarterly result, or earnings transcript (.pdf / .txt / .csv) to unlock personalized document RAG!
            </div>
          )}
        </div>

        <div className="pt-2 border-t border-slate-800 text-[10px] text-slate-500 flex items-center gap-1.5">
          <Database className="w-3.5 h-3.5 text-emerald-400" />
          <span>{user ? `Private vault (UID #${user.user_id || user.id})` : 'Sign in for private docs'}</span>
        </div>
      </aside>

      {/* CENTER PANE: Document Reader + Live Chart + Share Stats + Watchlist (OpenBB multi-widget grid!) */}
      <section className="xl:col-span-5 flex flex-col gap-3">
        {/* Document Reader / Earnings Context */}
        <div className="rounded-xl border border-slate-800 bg-[#0d111a] p-4">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center gap-2">
              <FileText className="w-4 h-4 text-violet-400" />
              <span className="text-xs font-bold text-white">
                {activeDoc ? activeDoc.title : 'Document Reader & Filing Preview'}
              </span>
              {activeDoc && (
                <span className="px-2 py-0.5 rounded bg-violet-500/20 text-violet-300 text-[10px] font-mono">
                  {activeDoc.period}
                </span>
              )}
            </div>
            {activeDoc && (
              <button onClick={() => setActiveDoc(null)} className="text-slate-500 hover:text-white text-xs flex items-center gap-1">
                <X className="w-3.5 h-3.5" /> Detach
              </button>
            )}
          </div>
          {activeDoc ? (
            <div className="max-h-44 overflow-y-auto text-[11px] text-slate-300 leading-relaxed whitespace-pre-wrap font-mono bg-slate-950/70 rounded-lg p-3 border border-slate-800">
              {activeDoc.text_content}
            </div>
          ) : (
            <div className="text-xs text-slate-400 bg-slate-950/50 rounded-lg p-4 border border-slate-800/80">
              Select or upload a financial report in the left <strong>Document Vault</strong> to attach it to Copilot and extract structured <em>Financial Metric → Value → Exact Sentence</em> tables.
            </div>
          )}
        </div>

        {/* Synchronized Charting + Key Stats */}
        <div className="grid grid-cols-1 md:grid-cols-12 gap-3">
          <div className="md:col-span-8 rounded-xl border border-slate-800 bg-[#0d111a] p-3">
            <div className="flex items-center justify-between mb-1.5">
              <span className="text-xs font-bold text-white flex items-center gap-1.5">
                <BarChart3 className="w-3.5 h-3.5 text-cyan-400" /> Charting · {stock?.short_symbol || selectedSymbol}
              </span>
              <span className="font-mono text-xs text-emerald-400">{formatINR(stock?.last_price)} ({formatPct(stock?.day_change_pct)})</span>
            </div>
            <CandlestickChart candles={candles} height={210} mode="candlestick" showSMA showVolume />
          </div>

          <div className="md:col-span-4 rounded-xl border border-slate-800 bg-[#0d111a] p-3 space-y-2 text-[11px]">
            <div className="text-xs font-bold text-white border-b border-slate-800 pb-1.5">Key Statistics</div>
            {[
              ['Market Cap', formatMarketCap(stock?.market_cap)],
              ['P/E Ratio', stock?.pe_ratio ? `${stock.pe_ratio.toFixed(1)}x` : 'N/A'],
              ['ROE', stock?.roe ? `${stock.roe.toFixed(1)}%` : 'N/A'],
              ['Rev Growth', stock?.revenue_growth !== undefined && stock?.revenue_growth !== null ? `${stock.revenue_growth.toFixed(1)}%` : 'N/A'],
              ['Debt / Eq', stock?.debt_to_equity !== undefined && stock?.debt_to_equity !== null ? `${stock.debt_to_equity.toFixed(2)}x` : 'N/A'],
              ['RSI (14)', stock?.rsi_14 ? `${stock.rsi_14.toFixed(1)}` : 'N/A'],
              ['20D Vol', stock?.volatility_20d ? `${stock.volatility_20d.toFixed(1)}%` : 'N/A'],
            ].map(([k, v]) => (
              <div key={k} className="flex justify-between">
                <span className="text-slate-400">{k}</span>
                <span className="font-mono text-slate-100 font-medium">{v}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Watchlist Quick Table */}
        <div className="rounded-xl border border-slate-800 bg-[#0d111a] p-3 overflow-x-auto">
          <div className="text-xs font-bold text-white mb-2">Active Universe Watchlist</div>
          <table className="w-full text-[11px]">
            <thead>
              <tr className="text-slate-500 border-b border-slate-800 text-left">
                <th className="py-1">Ticker</th>
                <th className="py-1 text-right">Last</th>
                <th className="py-1 text-right">Day %</th>
                <th className="py-1 text-right">P/E</th>
              </tr>
            </thead>
            <tbody className="font-mono">
              {stocks.map((s: any) => (
                <tr key={s.symbol} onClick={() => onSelectSymbol(s.symbol)} className="border-b border-slate-800/50 hover:bg-slate-800/40 cursor-pointer">
                  <td className="py-1.5 font-sans font-semibold text-white">{s.short_symbol}</td>
                  <td className="py-1.5 text-right">{formatINR(s.last_price)}</td>
                  <td className={`py-1.5 text-right ${(s.day_change_pct || 0) >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>{formatPct(s.day_change_pct)}</td>
                  <td className="py-1.5 text-right text-slate-400">{s.pe_ratio?.toFixed(1) ?? 'N/A'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* RIGHT PANE: StockSense Copilot (OpenBB Copilot style!) */}
      <div className="xl:col-span-5 rounded-xl border border-slate-700/80 bg-[#121520] flex flex-col overflow-hidden max-h-[calc(100vh-140px)] min-h-[580px]">
        {/* Header */}
        <div className="px-4 py-3 border-b border-slate-800 bg-[#0e111a] space-y-2">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <span className="w-7 h-7 rounded-lg bg-violet-600/30 border border-violet-500/50 flex items-center justify-center">
                <Sparkles className="w-4 h-4 text-violet-300" />
              </span>
              <div>
                <div className="text-sm font-bold text-white">StockSense Copilot</div>
                <div className="text-[10px] text-violet-300">App-Aware Tool Agent + Personalized Document RAG</div>
              </div>
            </div>
          </div>
          {/* Context Chips (matching OpenBB screenshot!) */}
          <div className="flex flex-wrap items-center gap-1.5 text-[10px]">
            <span className="text-slate-500 mr-1">Context:</span>
            <span className="px-2 py-0.5 rounded bg-slate-800 border border-slate-700 text-slate-200 font-mono">
              {selectedSymbol.replace('.NS', '')}
            </span>
            {user && (
              <span className="px-2 py-0.5 rounded bg-emerald-500/15 border border-emerald-500/30 text-emerald-300">
                Portfolio &amp; Watchlist
              </span>
            )}
            {activeDoc && (
              <span className="px-2 py-0.5 rounded bg-violet-500/20 border border-violet-500/40 text-violet-200 flex items-center gap-1">
                {activeDoc.title}
                <button onClick={() => setActiveDoc(null)}><X className="w-2.5 h-2.5" /></button>
              </span>
            )}
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.map((m, idx) => (
            <div key={idx} className={m.role === 'user' ? 'flex justify-end' : 'space-y-2'}>
              {m.role === 'user' ? (
                <div className="max-w-[85%] rounded-xl px-3.5 py-2.5 bg-gradient-to-r from-violet-600 to-purple-600 text-white text-xs font-medium shadow-md">
                  {m.content}
                </div>
              ) : (
                <div className="space-y-2">
                  {/* Collapsible Step-by-step Reasoning (OpenBB style!) */}
                  {m.reasoning_steps && m.reasoning_steps.length > 0 && (
                    <div className="rounded-lg border border-slate-800 bg-slate-900/70 overflow-hidden">
                      <button
                        onClick={() => toggleReasoning(idx)}
                        className="w-full px-3 py-1.5 flex items-center justify-between text-[11px] text-cyan-300 hover:bg-slate-800/50"
                      >
                        <span className="flex items-center gap-1.5 font-medium">
                          <Sparkles className="w-3 h-3" /> Step-by-step reasoning ({m.reasoning_steps.length} tools)
                        </span>
                        {m.showReasoning ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                      </button>
                      {m.showReasoning && (
                        <div className="px-3 pb-2 space-y-1 border-t border-slate-800/80 pt-1.5">
                          {m.reasoning_steps.map((s, si) => (
                            <div key={si} className="text-[10px] flex justify-between gap-2 text-slate-300">
                              <span><code className="text-emerald-300">{s.tool}()</code> — {s.detail}</span>
                              <span className="font-mono text-slate-500 shrink-0">{s.duration_ms}ms</span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}

                  {/* Main Text Reply */}
                  <div className="space-y-1 text-xs text-slate-200 leading-relaxed">
                    {m.content.split('\n').map((line, li) => {
                      if (line.startsWith('### ')) return <h4 key={li} className="text-sm font-bold text-white mt-1" dangerouslySetInnerHTML={{ __html: renderInlineMd(line.slice(4)) }} />
                      if (line.startsWith('- ')) return <li key={li} className="ml-4 list-disc" dangerouslySetInnerHTML={{ __html: renderInlineMd(line.slice(2)) }} />
                      if (line.startsWith('> ')) return <blockquote key={li} className="border-l-2 border-violet-500 pl-2.5 text-slate-300 italic">{line.slice(2)}</blockquote>
                      if (!line.trim()) return <div key={li} className="h-1" />
                      return <p key={li} dangerouslySetInnerHTML={{ __html: renderInlineMd(line) }} />
                    })}
                  </div>

                  {/* Structured Tables (OpenBB Copilot style!) */}
                  {m.tables?.map((tbl, ti) => (
                    <div key={ti} className="rounded-lg border border-slate-700/80 overflow-x-auto bg-slate-950/80">
                      <div className="px-3 py-1.5 bg-slate-900 border-b border-slate-800 text-[11px] font-bold text-slate-200">
                        {tbl.title}
                      </div>
                      <table className="w-full text-[10.5px]">
                        <thead className="bg-slate-900/60 text-slate-400">
                          <tr>
                            {tbl.columns.map((c, ci) => (
                              <th key={ci} className="py-1.5 px-2.5 text-left font-semibold whitespace-nowrap">{c}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody>
                          {tbl.rows.map((r, ri) => (
                            <tr key={ri} className="border-t border-slate-800/70 odd:bg-slate-900/25">
                              {r.map((cell, ci) => (
                                <td key={ci} className="py-1.5 px-2.5 text-slate-200 align-top">{String(cell)}</td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  ))}

                  {/* Action / PDF Download Buttons */}
                  {m.actions && m.actions.length > 0 && (
                    <div className="flex flex-wrap gap-2 pt-1">
                      {m.actions.map((a, ai) =>
                        a.href ? (
                          <a
                            key={ai}
                            href={a.href}
                            target="_blank"
                            rel="noreferrer"
                            className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-[11px] font-semibold"
                          >
                            <Download className="w-3 h-3" /> {a.label}
                          </a>
                        ) : (
                          <button
                            key={ai}
                            onClick={() => a.route && navigate(a.route)}
                            className="px-3 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-cyan-300 text-[11px] font-semibold"
                          >
                            {a.label} →
                          </button>
                        )
                      )}
                    </div>
                  )}

                  {/* Citation Pills */}
                  {m.citations && m.citations.length > 0 && (
                    <div className="flex flex-wrap gap-1 pt-1">
                      {m.citations.map((c, ci) => (
                        <span key={ci} className="text-[9px] px-1.5 py-0.5 rounded bg-violet-500/10 border border-violet-500/25 text-violet-300 truncate max-w-[200px]">
                          [{c.period}] {c.title}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}
          {sending && (
            <div className="text-xs text-violet-300 flex items-center gap-2">
              <div className="w-2 h-2 rounded-full bg-violet-400 animate-ping" />
              Calling app tools &amp; retrieving grounded data…
            </div>
          )}
          <div ref={endRef} />
        </div>

        {/* Quick Copilot Prompt Pills */}
        <div className="px-3 py-2 border-t border-slate-800 flex gap-1.5 overflow-x-auto bg-[#0c0f17]">
          {COPILOT_PROMPTS.map((p) => (
            <button
              key={p}
              onClick={() => ask(p)}
              className="px-2.5 py-1 rounded-full bg-slate-900 border border-slate-700 hover:border-violet-500/60 text-[10px] text-slate-300 whitespace-nowrap transition"
            >
              {p.length > 36 ? p.slice(0, 34) + '…' : p}
            </button>
          ))}
        </div>

        {/* Composer */}
        <form onSubmit={(e) => { e.preventDefault(); ask() }} className="p-3 border-t border-slate-800 bg-[#0b0e16] flex items-center gap-2">
          <button
            type="button"
            onClick={() => fileRef.current?.click()}
            className="p-2 rounded-lg bg-slate-900 border border-slate-700 text-slate-400 hover:text-violet-300"
            title="Upload annual/quarterly report"
          >
            <Paperclip className="w-4 h-4" />
          </button>
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={activeDoc ? `Ask about "${activeDoc.title}"…` : 'Ask a question across the entire app…'}
            className="flex-1 px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white focus:outline-none focus:border-violet-500"
          />
          <button
            type="submit"
            disabled={sending || !input.trim()}
            className="p-2 rounded-lg bg-violet-600 hover:bg-violet-500 text-white disabled:opacity-50"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </div>
  )
}
