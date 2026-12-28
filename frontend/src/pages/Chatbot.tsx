import React, { useEffect, useRef, useState } from 'react'
import { Send, Bot, User, Wrench, Database, Sparkles, Upload } from 'lucide-react'
import { api } from '../lib/api'
import { useAuth } from '../context/AuthContext'
import { CandlestickChart } from '../components/CandlestickChart'
import { GaugeRing } from '../components/GaugeRing'
import { formatVolume } from '../lib/format'
import { Candle } from '../lib/types'

interface Props {
  selectedSymbol: string
  onSelectSymbol: (sym: string) => void
}

interface ChatMsg {
  role: 'user' | 'assistant'
  content: string
  tool_trace?: any[]
  sources?: any[]
  engine?: string
}

const SUGGESTIONS = [
  'Analyse TCS and tell me how it performed over the last six months',
  'Is Reliance financially healthy?',
  'Compare TCS and Infosys',
  'What does an RSI of 35 indicate?',
  'Explain the difference between P/E and P/B ratios',
  'Find companies with low debt and ROE above 15%',
]

function formatInline(s: string) {
  return s
    .replace(/\*\*(.*?)\*\*/g, '<strong class="text-white">$1</strong>')
    .replace(/\*(.*?)\*/g, '<em class="text-slate-400">$1</em>')
    .replace(/`(.*?)`/g, '<code class="px-1 bg-slate-800 rounded text-cyan-300">$1</code>')
}

function renderFormatted(text: string) {
  const lines = text.split('\n')
  const nodes: React.ReactNode[] = []
  let i = 0
  while (i < lines.length) {
    const line = lines[i]
    // Render contiguous Markdown pipe tables as crisp HTML tables
    if (line.trim().startsWith('|') && line.includes('|', 1)) {
      const tableLines: string[] = []
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        tableLines.push(lines[i].trim())
        i++
      }
      const parseRow = (r: string) =>
        r.replace(/^\|/, '').replace(/\|$/, '').split('|').map((c) => c.trim())
      const rows = tableLines
        .filter((r) => !/^\|[\s\-:|]+\|$/.test(r))
        .map(parseRow)
      if (rows.length > 0) {
        const [head, ...body] = rows
        nodes.push(
          <div key={`tbl-${i}`} className="overflow-x-auto my-2 rounded-lg border border-slate-700/80">
            <table className="w-full text-[11px]">
              <thead className="bg-slate-800/90 text-cyan-300">
                <tr>
                  {head.map((h, hi) => (
                    <th key={hi} className={`py-1.5 px-2.5 font-semibold ${hi === 0 ? 'text-left' : 'text-right'}`}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {body.map((r, ri) => (
                  <tr key={ri} className="border-t border-slate-800/80 odd:bg-slate-900/40">
                    {r.map((cell, ci) => (
                      <td
                        key={ci}
                        className={`py-1.5 px-2.5 ${ci === 0 ? 'text-left text-slate-200' : 'text-right font-mono text-slate-100'}`}
                        dangerouslySetInnerHTML={{ __html: formatInline(cell) }}
                      />
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      }
      continue
    }
    if (line.startsWith('### ')) {
      nodes.push(<h4 key={i} className="text-sm font-bold text-cyan-300 mt-2 mb-1">{line.slice(4)}</h4>)
    } else if (line.startsWith('- ')) {
      nodes.push(
        <li
          key={i}
          className="ml-4 list-disc text-xs text-slate-200 leading-relaxed"
          dangerouslySetInnerHTML={{ __html: formatInline(line.slice(2)) }}
        />
      )
    } else if (!line.trim()) {
      nodes.push(<div key={i} className="h-1.5" />)
    } else {
      nodes.push(
        <p
          key={i}
          className="text-xs text-slate-200 leading-relaxed"
          dangerouslySetInnerHTML={{ __html: formatInline(line) }}
        />
      )
    }
    i++
  }
  return nodes
}

export const Chatbot: React.FC<Props> = ({ selectedSymbol, onSelectSymbol }) => {
  const { user } = useAuth()
  const [candles, setCandles] = useState<Candle[]>([])
  const [stock, setStock] = useState<any>(null)
  const [ragStats, setRagStats] = useState<any>(null)
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [showIngest, setShowIngest] = useState(false)
  const [docTitle, setDocTitle] = useState('')
  const [docBody, setDocBody] = useState('')
  const [messages, setMessages] = useState<ChatMsg[]>([
    {
      role: 'assistant',
      content: `Hello! I'm **FinAI**, your **StockSense AI** research agent powered by live backend tools and **Qdrant RAG**.\nAsk me to analyze any NSE stock, compare companies, explain financial ratios, screen stocks, or summarize news — I will automatically choose the right tools and show my tool execution trace.`,
      engine: 'StockSense Tool Agent + Qdrant RAG',
    },
  ])
  const bottomRef = useRef<HTMLDivElement>(null)
  const restoredChatsRef = useRef<number | null>(null)

  // Restore last saved FinAI conversation automatically when user logs in
  useEffect(() => {
    if (!user) {
      restoredChatsRef.current = null
      return
    }
    const uid = user.user_id || user.id
    if (restoredChatsRef.current === uid) return
    restoredChatsRef.current = uid
    api.listConversations().then((convs) => {
      const latest = convs?.[0]
      if (latest?.messages?.length) {
        setMessages(latest.messages.map((m: any) => ({
          role: m.role,
          content: m.content,
          tool_trace: m.tool_trace,
        })))
      }
    }).catch(() => {})
  }, [user])

  useEffect(() => {
    api.getHistory(selectedSymbol, '6m').then((r) => setCandles(r.candles || [])).catch(() => {})
    api.getStock(selectedSymbol).then(setStock).catch(() => {})
    api.ragStats().then(setRagStats).catch(() => {})
  }, [selectedSymbol])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  const send = async (text?: string) => {
    const msg = (text ?? input).trim()
    if (!msg || loading) return
    setInput('')
    setMessages((prev) => [...prev, { role: 'user', content: msg }])
    setLoading(true)
    try {
      const res = await api.chat(msg, selectedSymbol)
      if (res.symbol && res.symbol !== selectedSymbol && res.symbol.endsWith('.NS')) {
        onSelectSymbol(res.symbol)
      }
      setMessages((prev) => [...prev, {
        role: 'assistant',
        content: res.reply,
        tool_trace: res.tool_trace,
        sources: res.sources,
        engine: res.engine,
      }])
    } catch (e: any) {
      setMessages((prev) => [...prev, { role: 'assistant', content: `Error: ${e.message}` }])
    } finally {
      setLoading(false)
    }
  }

  const handleIngest = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!docTitle.trim() || docBody.trim().length < 30) return
    await api.ragIngest({
      symbol: selectedSymbol,
      title: docTitle,
      doc_type: 'earnings_release',
      period: 'FY2026',
      source: 'User Upload',
      content: docBody,
    })
    setDocTitle('')
    setDocBody('')
    setShowIngest(false)
    api.ragStats().then(setRagStats)
    setMessages((prev) => [...prev, { role: 'assistant', content: `Indexed **"${docTitle}"** into Qdrant vector database for **${selectedSymbol}**. You can now ask questions grounded in this document!` }])
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 h-[calc(100vh-145px)] min-h-[620px]">
      {/* Left Panel: Live Charts + Volume / Volatility / RSI Circular Gauges (Image 6!) */}
      <div className="lg:col-span-7 flex flex-col gap-4 overflow-y-auto pr-1">
        <div className="ss-card p-4">
          <div className="flex items-center justify-between mb-2">
            <div>
              <h2 className="text-sm font-bold text-white">{stock?.name || selectedSymbol} — Live Context</h2>
              <div className="text-[11px] text-slate-400">Synchronized with FinAI tool calls</div>
            </div>
            <button
              onClick={() => setShowIngest(!showIngest)}
              className="px-2.5 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-cyan-300 flex items-center gap-1.5"
            >
              <Upload className="w-3.5 h-3.5" /> Add RAG Doc
            </button>
          </div>

          {showIngest && (
            <form onSubmit={handleIngest} className="mb-3 p-3 rounded-lg bg-slate-900 border border-slate-700 space-y-2">
              <div className="text-xs font-semibold text-cyan-300">Ingest Financial Report / Earnings Release into Qdrant</div>
              <input value={docTitle} onChange={(e) => setDocTitle(e.target.value)} placeholder="Document title (e.g. Q3 FY26 Earnings Highlights)" className="w-full px-3 py-1.5 rounded bg-slate-950 border border-slate-700 text-xs text-white" />
              <textarea value={docBody} onChange={(e) => setDocBody(e.target.value)} rows={3} placeholder="Paste financial filing text (min 30 chars)..." className="w-full px-3 py-1.5 rounded bg-slate-950 border border-slate-700 text-xs text-white" />
              <button type="submit" className="px-3 py-1.5 rounded bg-emerald-600 text-white text-xs font-semibold">Embed &amp; Store in Qdrant</button>
            </form>
          )}

          <CandlestickChart candles={candles} height={310} mode="candlestick" showSMA showVolume />
        </div>

        <div className="ss-card p-5 grid grid-cols-3 gap-4 items-center">
          <GaugeRing
            value={Math.min(100, ((stock?.volume || 0) / Math.max(stock?.avg_volume || 1, 1)) * 50)}
            displayValue={formatVolume(stock?.volume)}
            label="Volume"
            sublabel="Today"
            color="#22c55e"
            size={115}
          />
          <GaugeRing
            value={Math.min(100, (stock?.volatility_20d || 0) * 2.2)}
            displayValue={`${(stock?.volatility_20d || 0).toFixed(1)}%`}
            label="Volatility (20D)"
            sublabel="Annualized"
            color="#06b6d4"
            size={115}
          />
          <GaugeRing
            value={stock?.rsi_14 || 50}
            displayValue={`${(stock?.rsi_14 || 50).toFixed(0)}`}
            label="RSI (14)"
            sublabel={stock?.overall_signal || 'Neutral'}
            color={(stock?.rsi_14 || 50) > 70 ? '#ef4444' : (stock?.rsi_14 || 50) < 30 ? '#10b981' : '#3b82f6'}
            size={115}
          />
        </div>

        <div className="ss-card p-3 flex items-center justify-between text-xs text-slate-400">
          <span className="flex items-center gap-2"><Database className="w-4 h-4 text-emerald-400" /> Qdrant Vector DB: <strong className="text-slate-200">{ragStats?.storage_mode || 'local_embedded'}</strong></span>
          <span className="font-mono text-cyan-300">{ragStats?.vectors_count ?? 0} embedded chunks</span>
        </div>
      </div>

      {/* Right Panel: FinAI Agentic Chat (Image 6!) */}
      <div className="lg:col-span-5 ss-card flex flex-col overflow-hidden">
        <div className="px-4 py-3 border-b border-slate-800 flex items-center justify-between bg-slate-900/60">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-full bg-emerald-500/20 border border-emerald-500/40 flex items-center justify-center">
              <Bot className="w-4 h-4 text-emerald-400" />
            </div>
            <div>
              <div className="text-sm font-bold text-white">FinAI Research Agent</div>
              <div className="text-[10px] text-emerald-400">● Tool Calling + Qdrant RAG Active</div>
            </div>
          </div>
          <Sparkles className="w-4 h-4 text-cyan-400" />
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-3">
          {messages.map((m, idx) => (
            <div key={idx} className={`flex gap-2.5 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              {m.role === 'assistant' && (
                <div className="w-7 h-7 rounded-full bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center shrink-0 mt-0.5">
                  <Bot className="w-3.5 h-3.5 text-emerald-400" />
                </div>
              )}
              <div className={`max-w-[88%] rounded-xl px-3.5 py-2.5 ${
                m.role === 'user'
                  ? 'bg-blue-600 text-white text-xs'
                  : 'bg-slate-900/90 border border-slate-800 space-y-1'
              }`}>
                {m.role === 'assistant' && m.tool_trace && m.tool_trace.length > 0 && (
                  <div className="mb-2 pb-2 border-b border-slate-800/80">
                    <div className="text-[10px] text-cyan-400 font-semibold flex items-center gap-1 mb-1">
                      <Wrench className="w-3 h-3" /> Agent Tool Execution ({m.tool_trace.length} steps)
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {m.tool_trace.map((t, ti) => (
                        <span key={ti} className="px-1.5 py-0.5 rounded bg-slate-800 text-[10px] font-mono text-emerald-300">
                          ✓ {t.tool}() {t.result_summary ? `· ${t.result_summary}` : ''}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
                <div>{renderFormatted(m.content)}</div>
                {m.sources && m.sources.length > 0 && (
                  <div className="pt-2 mt-2 border-t border-slate-800/80 flex flex-wrap gap-1">
                    {m.sources.slice(0, 4).map((s, si) => (
                      <span key={si} className="text-[9px] px-1.5 py-0.5 rounded bg-blue-500/10 text-blue-300 truncate max-w-[190px]">
                        [{s.type}] {s.title}
                      </span>
                    ))}
                  </div>
                )}
              </div>
              {m.role === 'user' && (
                <div className="w-7 h-7 rounded-full bg-blue-500/20 flex items-center justify-center shrink-0 mt-0.5">
                  <User className="w-3.5 h-3.5 text-blue-300" />
                </div>
              )}
            </div>
          ))}
          {loading && (
            <div className="flex items-center gap-2 text-xs text-cyan-400 px-2">
              <div className="w-2 h-2 rounded-full bg-cyan-400 animate-ping" />
              Calling market data, fundamental, technical, news &amp; RAG tools...
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Prompt chips */}
        <div className="px-3 py-2 border-t border-slate-800/70 flex gap-1.5 overflow-x-auto bg-slate-950/50">
          {SUGGESTIONS.map((s) => (
            <button
              key={s}
              onClick={() => send(s)}
              className="px-2.5 py-1 rounded-full bg-slate-900 border border-slate-700 hover:border-cyan-500/50 text-[10px] text-slate-300 whitespace-nowrap transition"
            >
              {s.length > 34 ? s.slice(0, 32) + '…' : s}
            </button>
          ))}
        </div>

        {/* Input */}
        <form onSubmit={(e) => { e.preventDefault(); send() }} className="p-3 border-t border-slate-800 flex gap-2 bg-[#0a0f1c]">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask FinAI about any NSE stock, comparison, or ratio..."
            className="flex-1 px-3.5 py-2 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white focus:outline-none focus:border-emerald-500"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold flex items-center gap-1 disabled:opacity-50"
          >
            <Send className="w-3.5 h-3.5" /> Ask
          </button>
        </form>
      </div>
    </div>
  )
}
