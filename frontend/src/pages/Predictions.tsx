import React, { useEffect, useState } from 'react'
import {
  ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, Legend, AreaChart, Area, BarChart, Bar,
} from 'recharts'
import { BrainCircuit, RefreshCw, AlertTriangle, TrendingUp, TrendingDown } from 'lucide-react'
import { api } from '../lib/api'
import { useWorkspace } from '../context/WorkspaceContext'
import { formatINR } from '../lib/format'

interface Props {
  selectedSymbol: string
  onSelectSymbol?: (sym: string) => void
  overview?: any
}

const QUICK_PICKS = ['RELIANCE.NS', 'TCS.NS', 'INFY.NS', 'HDFCBANK.NS', 'ICICIBANK.NS', 'SBIN.NS', 'BHARTIARTL.NS', 'ITC.NS', 'LT.NS', 'ETERNAL.NS']

const MODEL_COLORS: Record<string, string> = {
  actual: '#38bdf8',
  'Linear Regression': '#22c55e',
  'SVM (SVR)': '#eab308',
  'Random Forest': '#ef4444',
  XGBoost: '#a855f7',
  LightGBM: '#f97316',
  'LSTM-Seq Neural': '#ec4899',
}

export const Predictions: React.FC<Props> = ({ selectedSymbol, onSelectSymbol, overview }) => {
  const { state: ws, updateWorkspace } = useWorkspace()
  const [horizon, setHorizonState] = useState(ws.forecast_horizon || 5)
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const setHorizon = (h: number) => { setHorizonState(h); updateWorkspace({ forecast_horizon: h }) }
  useEffect(() => {
    if (ws.forecast_horizon) setHorizonState(ws.forecast_horizon)
  }, [ws.forecast_horizon])
  const stocks = overview?.stocks || []

  const run = async (retrain = false) => {
    setLoading(true)
    setError('')
    try {
      const res = await api.getPredictions(selectedSymbol, horizon, retrain)
      setData(res)
    } catch (e: any) {
      setError(e.message || 'Forecast failed')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    run(false)
  }, [selectedSymbol, horizon])

  return (
    <div className="space-y-4">
      {/* Inline Company Selector Bar — switch directly inside ML Forecast */}
      <div className="ss-card p-3.5 flex flex-wrap items-center justify-between gap-3">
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

      <div className="ss-card p-4 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-lg font-bold text-white flex items-center gap-2">
            <BrainCircuit className="w-5 h-5 text-cyan-400" /> AI Stock Prediction Engine — {selectedSymbol.replace('.NS', '')}
          </h1>
          <p className="text-xs text-slate-400">
            Strict chronological walk-forward testing (no data leakage) comparing Linear Regression, SVR, Random Forest, XGBoost, LightGBM &amp; Sequential Neural Net vs Naive Baseline.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {[5, 10, 20].map((h) => (
            <button
              key={h}
              onClick={() => setHorizon(h)}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold ${horizon === h ? 'bg-blue-600 text-white' : 'bg-slate-800 text-slate-300'}`}
            >
              {h}D Horizon
            </button>
          ))}
          <button
            onClick={() => run(true)}
            disabled={loading}
            className="px-3 py-1.5 rounded-lg bg-cyan-500/20 border border-cyan-500/40 text-cyan-300 text-xs font-semibold flex items-center gap-1.5"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} /> Retrain
          </button>
        </div>
      </div>

      {loading && <div className="ss-card p-12 text-center text-slate-400">Training 6 ML models chronologically on {selectedSymbol} ({horizon}D horizon)...</div>}
      {error && <div className="ss-card p-6 text-rose-400 text-sm">{error}</div>}

      {!loading && data && (
        <>
          {/* Forecast KPI Summary Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <div className="ss-card p-4">
              <div className="text-[11px] text-slate-400">Current Price (as of {data.as_of_date})</div>
              <div className="text-2xl font-extrabold font-mono text-white mt-1">{formatINR(data.current_price)}</div>
            </div>
            <div className="ss-card p-4">
              <div className="text-[11px] text-slate-400">Ensemble Predicted ({data.horizon_days} Trading Days)</div>
              <div className="text-2xl font-extrabold font-mono text-cyan-400 mt-1">{formatINR(data.ensemble_predicted_price)}</div>
              <div className={`text-xs font-mono font-semibold flex items-center gap-1 mt-0.5 ${data.ensemble_return_pct >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                {data.ensemble_return_pct >= 0 ? <TrendingUp className="w-3.5 h-3.5" /> : <TrendingDown className="w-3.5 h-3.5" />}
                {data.ensemble_return_pct > 0 ? '+' : ''}{data.ensemble_return_pct}% ({data.direction} scenario)
              </div>
            </div>
            <div className="ss-card p-4">
              <div className="text-[11px] text-slate-400">{data.prediction_interval.confidence_level}</div>
              <div className="text-lg font-bold font-mono text-white mt-1">
                {formatINR(data.prediction_interval.low, 0)} – {formatINR(data.prediction_interval.high, 0)}
              </div>
              <div className="text-[11px] text-slate-400 mt-0.5">Confidence: {data.confidence_label}</div>
            </div>
            <div className="ss-card p-4">
              <div className="text-[11px] text-slate-400">Best Model (Lowest RMSE)</div>
              <div className="text-lg font-bold text-emerald-400 mt-1">{data.best_model}</div>
              <div className="text-[11px] text-slate-400 font-mono mt-0.5">Train: {data.train_samples} · Test: {data.test_samples} bars</div>
            </div>
          </div>

          {/* Multi-Model Comparison Chart (Image 5 style!) */}
          <div className="ss-card p-4">
            <h3 className="text-sm font-semibold text-white mb-1">Comparison of Predicted Stock Prices (Out-of-Sample Walk-Forward Test)</h3>
            <p className="text-[11px] text-slate-400 mb-3">Actual historical close vs predictions from each ML model on unseen future test window</p>
            <div className="h-[370px]">
              <ResponsiveContainer>
                <LineChart data={data.comparison_series}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} tickFormatter={(d) => d.slice(5)} />
                  <YAxis domain={['auto', 'auto']} tick={{ fill: '#64748b', fontSize: 10 }} />
                  <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155', fontSize: 11 }} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Line type="monotone" dataKey="actual" name="Actual" stroke={MODEL_COLORS.actual} strokeWidth={2.4} dot={false} />
                  {Object.keys(MODEL_COLORS).filter((k) => k !== 'actual').map((mName) => {
                    const row = data.leaderboard.find((r: any) => r.model === mName)
                    return (
                      <Line
                        key={mName}
                        type="monotone"
                        dataKey={mName}
                        name={`${mName} (RMSE: ${row?.rmse ?? '-'})`}
                        stroke={MODEL_COLORS[mName]}
                        strokeWidth={1.3}
                        dot={false}
                        strokeOpacity={0.9}
                      />
                    )
                  })}
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Forecast Interval Path & Feature Importance */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="ss-card p-4">
              <h3 className="text-sm font-semibold text-white mb-2">Projected Scenario Path ({data.horizon_days} Trading Days)</h3>
              <div className="h-[240px]">
                <ResponsiveContainer>
                  <AreaChart data={data.forecast_path}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 10 }} tickFormatter={(d) => d.slice(5)} />
                    <YAxis domain={['auto', 'auto']} tick={{ fill: '#64748b', fontSize: 10 }} />
                    <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155', fontSize: 12 }} />
                    <Area type="monotone" dataKey="high" stroke="#06b6d4" fill="#06b6d4" fillOpacity={0.12} name="Upper 80%" />
                    <Area type="monotone" dataKey="forecast" stroke="#10b981" fill="#10b981" fillOpacity={0.2} strokeWidth={2} name="Ensemble Forecast" />
                    <Area type="monotone" dataKey="low" stroke="#f97316" fill="#0d1321" fillOpacity={0.7} name="Lower 80%" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
            <div className="ss-card p-4">
              <h3 className="text-sm font-semibold text-white mb-2">Top Feature Importances (Random Forest)</h3>
              <div className="h-[240px]">
                <ResponsiveContainer>
                  <BarChart data={data.feature_importance} layout="vertical" margin={{ left: 30 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis type="number" tick={{ fill: '#64748b', fontSize: 10 }} />
                    <YAxis type="category" dataKey="feature" width={95} tick={{ fill: '#cbd5e1', fontSize: 10 }} />
                    <Tooltip contentStyle={{ background: '#0f172a', border: '1px solid #334155', fontSize: 12 }} />
                    <Bar dataKey="importance" name="Importance %" fill="#3b82f6" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Model Leaderboard Table */}
          <div className="ss-card p-4 overflow-x-auto">
            <h3 className="text-sm font-semibold text-white mb-3">Walk-Forward Model Evaluation Leaderboard</h3>
            <table className="w-full text-xs">
              <thead>
                <tr className="text-slate-400 border-b border-slate-800 text-left">
                  <th className="py-2">Model</th>
                  <th className="py-2 text-right">RMSE (₹)</th>
                  <th className="py-2 text-right">MAE (₹)</th>
                  <th className="py-2 text-right">MAPE %</th>
                  <th className="py-2 text-right">Dir. Acc %</th>
                  <th className="py-2 text-right">Predicted ({data.horizon_days}D)</th>
                  <th className="py-2 text-center">vs Naive Baseline</th>
                </tr>
              </thead>
              <tbody>
                {data.leaderboard.map((m: any) => (
                  <tr key={m.model} className="border-b border-slate-800/60 hover:bg-slate-800/40 font-mono">
                    <td className="py-2 font-sans font-semibold text-slate-200">{m.model}</td>
                    <td className="py-2 text-right text-cyan-300">{m.rmse}</td>
                    <td className="py-2 text-right text-slate-300">{m.mae}</td>
                    <td className="py-2 text-right text-slate-400">{m.mape}%</td>
                    <td className="py-2 text-right text-slate-200">{m.directional_accuracy}%</td>
                    <td className={`py-2 text-right font-semibold ${m.predicted_return_pct >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {formatINR(m.predicted_price)} ({m.predicted_return_pct > 0 ? '+' : ''}{m.predicted_return_pct}%)
                    </td>
                    <td className="py-2 text-center">
                      {m.model.includes('Naive') ? (
                        <span className="text-slate-500 font-sans text-[10px]">Baseline</span>
                      ) : m.beats_baseline ? (
                        <span className="px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 text-[10px] font-sans font-semibold">Outperforms</span>
                      ) : (
                        <span className="px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-300 text-[10px] font-sans">Similar/Lags</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 flex items-start gap-2.5 text-xs text-amber-200">
            <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{data.disclaimer}</span>
          </div>
        </>
      )}
    </div>
  )
}
