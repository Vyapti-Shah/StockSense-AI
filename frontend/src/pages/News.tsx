import React, { useEffect, useState } from 'react'
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from 'recharts'
import { Search, Sparkles, ExternalLink, Calendar, Loader2 } from 'lucide-react'
import { api } from '../lib/api'
import { useWorkspace } from '../context/WorkspaceContext'
import { NewsArticle } from '../lib/types'
import { timeAgo } from '../lib/format'

interface Props {
  selectedSymbol: string
}

const COLORS = ['#10b981', '#64748b', '#ef4444']

export const News: React.FC<Props> = ({ selectedSymbol }) => {
  const { state: ws, updateWorkspace } = useWorkspace()
  const [ticker, setTickerState] = useState(ws.news_scope || 'ALL')
  const [filter, setFilterState] = useState(ws.news_filter || '')
  const setTicker = (v: string) => { setTickerState(v); updateWorkspace({ news_scope: v }) }
  const setFilter = (v: string) => { setFilterState(v); updateWorkspace({ news_filter: v }) }
  useEffect(() => {
    if (ws.news_scope) setTickerState(ws.news_scope)
    if (ws.news_filter !== undefined) setFilterState(ws.news_filter)
  }, [ws.news_scope, ws.news_filter])
  const [newsData, setNewsData] = useState<{ stats: any; articles: NewsArticle[] }>({ stats: {}, articles: [] })
  const [events, setEvents] = useState<any[]>([])
  const [analyzing, setAnalyzing] = useState(false)
  const [toast, setToast] = useState('')

  const load = async (sym = ticker, sent = filter) => {
    const res = await api.getNews(sym, sent, 35)
    setNewsData(res)
  }

  useEffect(() => {
    load(ticker, filter)
    api.getEvents().then(setEvents).catch(() => {})
  }, [ticker, filter])

  const handleAnalyze = async () => {
    setAnalyzing(true)
    setToast('')
    try {
      const target = ticker === 'ALL' ? selectedSymbol : ticker
      const res = await api.analyzeNews(target)
      setNewsData(res)
      setTicker(target)
      setToast(`Fetched & analyzed ${res.newly_fetched} fresh article(s) for ${target}.`)
    } catch (e: any) {
      setToast(e.message || 'Could not fetch live news right now.')
    } finally {
      setAnalyzing(false)
    }
  }

  const st = newsData.stats || { total: 0, positive: 0, neutral: 0, negative: 0, positive_pct: 0, neutral_pct: 0, negative_pct: 0, bias: 'Neutral' }
  const pieData = [
    { name: 'Positive', value: st.positive || 0 },
    { name: 'Neutral', value: st.neutral || 0 },
    { name: 'Negative', value: st.negative || 0 },
  ]

  return (
    <div className="space-y-4">
      {/* SentimentIQ Search & Analyze Bar (Image 4) */}
      <div className="ss-card p-4 flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            value={ticker}
            onChange={(e) => setTicker(e.target.value.toUpperCase() || 'ALL')}
            placeholder="Enter NSE ticker (e.g. RELIANCE, TCS, INFY, ALL)"
            className="w-full pl-9 pr-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-sm text-white focus:outline-none focus:border-blue-500"
          />
        </div>
        <button onClick={() => setTicker('ALL')} className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200">Market</button>
        <button onClick={() => setTicker(selectedSymbol)} className="px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-cyan-300">
          {selectedSymbol.replace('.NS', '')}
        </button>
        <button
          onClick={handleAnalyze}
          disabled={analyzing}
          className="px-5 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-sm font-semibold flex items-center gap-2 transition disabled:opacity-60"
        >
          {analyzing ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
          Analyze News
        </button>
      </div>
      {toast && <div className="text-xs text-emerald-400 px-1">{toast}</div>}

      {/* Distribution Banner (Image 4 style) */}
      <div className="ss-card p-4 flex flex-wrap items-center gap-6">
        <div>
          <div className="text-[10px] text-slate-400 uppercase">Scope</div>
          <div className="text-lg font-extrabold text-white">{ticker.replace('.NS', '')}</div>
        </div>
        <div>
          <div className="text-[10px] text-slate-400 uppercase">Articles</div>
          <div className="text-lg font-mono font-bold text-white">{st.total}</div>
        </div>
        <div>
          <div className="text-[10px] text-slate-400 uppercase">Bias</div>
          <div className={`text-lg font-extrabold ${st.bias === 'Bullish' ? 'text-emerald-400' : st.bias === 'Bearish' ? 'text-rose-400' : 'text-amber-300'}`}>
            {st.bias}
          </div>
        </div>
        <div className="flex items-center gap-5 font-mono text-sm font-bold">
          <div><div className="text-[10px] text-emerald-400">POSITIVE</div>{st.positive}</div>
          <div><div className="text-[10px] text-slate-400">NEUTRAL</div>{st.neutral}</div>
          <div><div className="text-[10px] text-rose-400">NEGATIVE</div>{st.negative}</div>
        </div>
        <div className="flex-1 min-w-[200px]">
          <div className="text-[10px] text-slate-400 uppercase mb-1">Distribution</div>
          <div className="h-2.5 w-full rounded-full overflow-hidden flex bg-slate-800">
            <div style={{ width: `${st.positive_pct}%` }} className="bg-emerald-500 transition-all" />
            <div style={{ width: `${st.neutral_pct}%` }} className="bg-slate-500 transition-all" />
            <div style={{ width: `${st.negative_pct}%` }} className="bg-rose-500 transition-all" />
          </div>
        </div>
      </div>

      {/* Filter Pills */}
      <div className="flex flex-wrap gap-2">
        {[
          { key: '', label: `All (${st.total})` },
          { key: 'Positive', label: `Positive (${st.positive})` },
          { key: 'Neutral', label: `Neutral (${st.neutral})` },
          { key: 'Negative', label: `Negative (${st.negative})` },
        ].map((f) => (
          <button
            key={f.key}
            onClick={() => setFilter(f.key)}
            className={`px-3.5 py-1.5 rounded-full text-xs font-medium border transition ${
              filter === f.key
                ? 'bg-blue-600/25 border-blue-500 text-blue-300'
                : 'bg-slate-900 border-slate-800 text-slate-400 hover:text-white'
            }`}
          >
            {f.label}
          </button>
        ))}
      </div>

      {/* Main Split: Articles + Sentiment Donut & Economic Events */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="lg:col-span-8 space-y-3">
          {newsData.articles.map((art) => {
            const label = art.sentiment.label
            const badge =
              label === 'Positive'
                ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
                : label === 'Negative'
                ? 'bg-rose-500/15 text-rose-300 border-rose-500/30'
                : 'bg-slate-700/40 text-slate-300 border-slate-600/40'
            return (
              <div key={art.id} className="ss-card ss-card-hover p-4 transition">
                <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                  <div className="flex items-center gap-2 text-[11px]">
                    <span className={`px-2 py-0.5 rounded-full border font-semibold ${badge}`}>● {label}</span>
                    <span className="px-2 py-0.5 rounded-full bg-slate-800 text-slate-300 font-mono">
                      {Math.round(art.sentiment.confidence * 100)}% confidence
                    </span>
                    <span className="text-slate-400">{art.source}</span>
                    <span className="text-slate-500">· {timeAgo(art.published_at)}</span>
                  </div>
                  <a href={art.url} target="_blank" rel="noreferrer" className="text-slate-400 hover:text-cyan-400">
                    <ExternalLink className="w-4 h-4" />
                  </a>
                </div>
                <h3 className="text-sm font-bold text-white mb-2">{art.title}</h3>
                <div className="rounded-lg bg-slate-900/80 border border-slate-800 p-3 mb-2.5">
                  <div className="text-[10px] font-semibold text-blue-400 uppercase mb-1 flex items-center gap-1">
                    <Sparkles className="w-3 h-3" /> AI Summary · {art.event_type}
                  </div>
                  <p className="text-xs text-slate-300 leading-relaxed">{art.ai_summary}</p>
                  <p className="text-[11px] text-slate-500 mt-1.5 italic">{art.sentiment.market_relevance}</p>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {art.entities.map((e) => (
                    <span key={e} className="px-2 py-0.5 rounded bg-cyan-500/10 text-cyan-300 text-[10px] font-medium">@{e}</span>
                  ))}
                  {art.tags.map((t) => (
                    <span key={t} className="px-2 py-0.5 rounded bg-blue-500/10 text-blue-300 text-[10px]">#{t}</span>
                  ))}
                </div>
              </div>
            )
          })}
          {!newsData.articles.length && (
            <div className="ss-card p-10 text-center text-slate-400 text-sm">
              No articles match this filter. Click <strong>Analyze News</strong> to fetch live RSS headlines.
            </div>
          )}
        </div>

        {/* Right: Donut Overview + Economic Events Analyzer */}
        <aside className="lg:col-span-4 space-y-4">
          <div className="ss-card p-4">
            <div className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-1">Sentiment Overview</div>
            <div className="text-sm font-bold text-white mb-2">{ticker.replace('.NS', '')}</div>
            <div className="h-48">
              <ResponsiveContainer>
                <PieChart>
                  <Pie data={pieData} innerRadius={52} outerRadius={78} dataKey="value" paddingAngle={2}>
                    {pieData.map((_, i) => <Cell key={i} fill={COLORS[i]} />)}
                  </Pie>
                  <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155', fontSize: 12 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
            <div className="space-y-2 text-xs mt-1">
              {[
                { label: 'Positive', color: 'bg-emerald-500', pct: st.positive_pct, count: st.positive },
                { label: 'Neutral', color: 'bg-slate-500', pct: st.neutral_pct, count: st.neutral },
                { label: 'Negative', color: 'bg-rose-500', pct: st.negative_pct, count: st.negative },
              ].map((r) => (
                <div key={r.label} className="flex items-center justify-between">
                  <span className="flex items-center gap-2 text-slate-300"><span className={`w-2 h-2 rounded-full ${r.color}`} />{r.label}</span>
                  <span className="font-mono text-slate-200">{r.pct}% ({r.count})</span>
                </div>
              ))}
            </div>
          </div>

          <div className="ss-card p-4">
            <h3 className="text-xs font-semibold text-slate-300 uppercase tracking-wider mb-3 flex items-center gap-2">
              <Calendar className="w-3.5 h-3.5 text-cyan-400" /> Economic Events Analyzer
            </h3>
            <div className="space-y-2.5">
              {events.map((ev) => (
                <div key={ev.id} className="p-2.5 rounded-lg bg-slate-900/70 border border-slate-800">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-white">{ev.title}</span>
                    <span className={`text-[10px] px-1.5 py-0.5 rounded font-semibold shrink-0 ${ev.impact === 'High' ? 'bg-rose-500/20 text-rose-300' : 'bg-amber-500/20 text-amber-300'}`}>
                      {ev.impact}
                    </span>
                  </div>
                  <div className="text-[10px] text-cyan-400 font-mono mt-0.5">{ev.event_date} · {ev.category}</div>
                  <p className="text-[11px] text-slate-400 mt-1">{ev.summary}</p>
                  <div className="flex flex-wrap gap-1 mt-1.5">
                    {(ev.affected_sectors || []).map((s: string) => (
                      <span key={s} className="px-1.5 py-0.5 rounded bg-slate-800 text-[10px] text-slate-300">{s}</span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </aside>
      </div>
    </div>
  )
}
