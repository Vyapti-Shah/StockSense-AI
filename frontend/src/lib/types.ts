export interface Company {
  symbol: string
  short_symbol: string
  name: string
  sector: string
  industry: string
  exchange: string
  currency: string
  description?: string
  website?: string
  employees?: number | null
  last_price: number | null
  prev_close: number | null
  day_change: number | null
  day_change_pct: number | null
  open_price?: number | null
  day_high?: number | null
  day_low?: number | null
  volume?: number | null
  avg_volume?: number | null
  market_cap?: number | null
  week_52_high?: number | null
  week_52_low?: number | null
  beta?: number | null
  dividend_yield?: number | null
  pe_ratio?: number | null
  forward_pe?: number | null
  pb_ratio?: number | null
  ps_ratio?: number | null
  eps?: number | null
  roe?: number | null
  roce?: number | null
  debt_to_equity?: number | null
  revenue_growth?: number | null
  earnings_growth?: number | null
  net_profit_margin?: number | null
  operating_margin?: number | null
  current_ratio?: number | null
  ev_to_ebitda?: number | null
  free_cash_flow?: number | null
  total_revenue?: number | null
  net_income?: number | null
  data_source?: string
  updated_at?: string
  // Enriched on detail endpoint
  sparkline?: number[]
  volatility_20d?: number | null
  volatility_60d?: number | null
  rsi_14?: number | null
  overall_signal?: string
  health_radar?: { subject: string; score: number }[]
  health_label?: string
  sector_score?: number
  ai_insights?: {
    title: string
    summary: string
    source: string
    url: string
    published_at: string
    sentiment: string
    confidence: number
  }[]
  comparison_score?: number
  period_return_pct?: number | null
  sentiment_score?: number
  sentiment_label?: string
}

export interface MarketIndex {
  symbol: string
  short: string
  name: string
  last_price: number | null
  day_change: number | null
  day_change_pct: number | null
  day_high: number | null
  day_low: number | null
  sparkline: number[]
}

export interface Candle {
  time: string | number
  date: string
  open: number
  high: number
  low: number
  close: number
  volume: number
}

export interface NewsArticle {
  id: number
  symbol: string
  title: string
  summary: string
  ai_summary: string
  source: string
  url: string
  published_at: string
  event_type: string
  entities: string[]
  tags: string[]
  sentiment: {
    label: 'Positive' | 'Neutral' | 'Negative'
    score: number
    confidence: number
    model_name: string
    market_relevance: string
  }
}

export interface AuthUser {
  id: number
  email: string
  full_name: string
}
