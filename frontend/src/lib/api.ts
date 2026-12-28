const TOKEN_KEY = 'stocksense_jwt'

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string | null) {
  if (token) localStorage.setItem(TOKEN_KEY, token)
  else localStorage.removeItem(TOKEN_KEY)
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...((options.headers as Record<string, string>) || {}),
  }
  const token = getToken()
  if (token) headers['Authorization'] = `Bearer ${token}`

  const res = await fetch(path, { ...options, headers, credentials: 'include' })
  if (!res.ok) {
    let msg = `Request failed (${res.status})`
    try {
      const err = await res.json()
      msg = err.detail || err.error || msg
    } catch {
      /* ignore */
    }
    throw new Error(msg)
  }
  return res.json()
}

export const api = {
  // Market
  getOverview: () => request<any>('/api/market/overview'),
  searchStocks: (q: string) => request<any[]>(`/api/market/search?q=${encodeURIComponent(q)}`),
  getStock: (symbol: string) => request<any>(`/api/market/stock/${encodeURIComponent(symbol)}`),
  getHistory: (symbol: string, period: string) =>
    request<{ symbol: string; period: string; candles: any[] }>(
      `/api/market/history/${encodeURIComponent(symbol)}?period=${period}`
    ),
  refreshStock: (symbol: string) =>
    request<any>(`/api/market/refresh/${encodeURIComponent(symbol)}`, { method: 'POST' }),

  // Analysis
  getFullAnalysis: (symbol: string) =>
    request<any>(`/api/analysis/full/${encodeURIComponent(symbol)}`),
  getFundamentals: (symbol: string) =>
    request<any>(`/api/analysis/fundamentals/${encodeURIComponent(symbol)}`),
  getTechnicals: (symbol: string, period = '1y') =>
    request<any>(`/api/analysis/technicals/${encodeURIComponent(symbol)}?period=${period}`),
  getAnomalies: (symbol: string) =>
    request<any>(`/api/analysis/anomalies/${encodeURIComponent(symbol)}`),
  runScreener: (query: string) =>
    request<any>('/api/analysis/screener', { method: 'POST', body: JSON.stringify({ query }) }),

  // News & Macro Events
  getNews: (symbol = 'ALL', sentiment = '', limit = 30) => {
    const params = new URLSearchParams()
    if (symbol) params.set('symbol', symbol)
    if (sentiment) params.set('sentiment', sentiment)
    params.set('limit', String(limit))
    return request<any>(`/api/news?${params.toString()}`)
  },
  analyzeNews: (symbol: string) =>
    request<any>(`/api/news/analyze/${encodeURIComponent(symbol)}`, { method: 'POST' }),
  getEvents: () => request<any[]>('/api/news/events'),

  // ML Predictions
  getPredictions: (symbol: string, horizon = 5, retrain = false) =>
    request<any>(
      `/api/predictions/${encodeURIComponent(symbol)}?horizon=${horizon}&retrain=${retrain}`
    ),

  // AI Agent & RAG
  chat: (message: string, symbol?: string) =>
    request<any>('/api/agent/chat', {
      method: 'POST',
      body: JSON.stringify({ message, symbol }),
    }),
  ragStats: () => request<any>('/api/agent/rag/stats'),
  ragIngest: (payload: any) =>
    request<any>('/api/agent/rag/ingest', { method: 'POST', body: JSON.stringify(payload) }),

  // Comparison
  compare: (symbols: string[], period = '1y') =>
    request<any>('/api/comparison', {
      method: 'POST',
      body: JSON.stringify({ symbols, period }),
    }),

  // Auth v2 & Profile (Argon2id + HttpOnly Cookie + Bearer fallback)
  authRegister: (payload: { full_name: string; email: string; password: string; confirm_password: string; terms_accepted: boolean }) =>
    request<any>('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  authLogin: (payload: { email: string; password: string; remember_me: boolean }) =>
    request<any>('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  authDemoLogin: () => request<any>('/auth/demo-login', { method: 'POST' }),
  authLogout: () => request<any>('/auth/logout', { method: 'POST' }),
  authMe: () => request<any>('/auth/me'),
  authForgotPassword: (email: string) =>
    request<any>('/auth/forgot-password', { method: 'POST', body: JSON.stringify({ email }) }),
  authResetPassword: (payload: { token: string; new_password: string; confirm_password: string }) =>
    request<any>('/auth/reset-password', { method: 'POST', body: JSON.stringify(payload) }),
  updateProfile: (payload: any) =>
    request<any>('/users/profile', { method: 'PUT', body: JSON.stringify(payload) }),
  changePassword: (payload: { current_password: string; new_password: string; confirm_password: string }) =>
    request<any>('/users/password', { method: 'PUT', body: JSON.stringify(payload) }),
  deleteAccount: () => request<any>('/users/account', { method: 'DELETE' }),
  getPersonalDashboard: () => request<any>('/users/dashboard'),
  getWorkspaceState: () => request<Record<string, any>>('/users/workspace'),
  saveWorkspaceState: (patch: Record<string, any>) =>
    request<any>('/users/workspace', { method: 'PUT', body: JSON.stringify(patch) }),
  trackRecentlyViewed: (symbol: string) =>
    request<any>('/users/recently-viewed', { method: 'POST', body: JSON.stringify({ symbol }) }),
  listConversations: () => request<any[]>('/users/conversations'),
  deleteConversation: (id: number) => request<any>(`/users/conversations/${id}`, { method: 'DELETE' }),
  executeTrade: (payload: { symbol: string; tx_type: 'BUY' | 'SELL'; quantity: number; price?: number }) =>
    request<any>('/users/trade', { method: 'POST', body: JSON.stringify(payload) }),
  listTransactions: () => request<any[]>('/users/transactions'),

  // Auth, Watchlist, Portfolio & Alerts (legacy alias preserved)
  demoLogin: () => request<any>('/api/user/demo-login', { method: 'POST' }),
  login: (email: string, password: string) =>
    request<any>('/api/user/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  register: (email: string, full_name: string, password: string) =>
    request<any>('/api/user/register', {
      method: 'POST',
      body: JSON.stringify({ email, full_name, password }),
    }),
  me: () => request<any>('/api/user/me'),
  getWatchlist: () => request<any>('/api/user/watchlist'),
  addWatchlist: (symbol: string, notes = '') =>
    request<any>('/api/user/watchlist', { method: 'POST', body: JSON.stringify({ symbol, notes }) }),
  removeWatchlist: (symbol: string) =>
    request<any>(`/api/user/watchlist/${encodeURIComponent(symbol)}`, { method: 'DELETE' }),
  getPortfolio: () => request<any>('/api/user/portfolio'),
  addHolding: (payload: any) =>
    request<any>('/api/user/portfolio/holdings', { method: 'POST', body: JSON.stringify(payload) }),
  deleteHolding: (id: number) =>
    request<any>(`/api/user/portfolio/holdings/${id}`, { method: 'DELETE' }),
  getAlerts: () => request<any[]>('/api/user/alerts'),
  createAlert: (payload: any) =>
    request<any>('/api/user/alerts', { method: 'POST', body: JSON.stringify(payload) }),
  deleteAlert: (id: number) =>
    request<any>(`/api/user/alerts/${id}`, { method: 'DELETE' }),

  // Personalized Daily Market Briefing
  getTodayBriefing: () => request<any>('/api/briefing/today'),
  regenerateBriefing: () => request<any>('/api/briefing/generate', { method: 'POST' }),
  listBriefingHistory: () => request<any[]>('/api/briefing/history'),
  sendBriefingEmail: () => request<any>('/api/briefing/send-email', { method: 'POST' }),
  updateBriefingPrefs: (payload: { daily_email_enabled: boolean; briefing_time: string }) =>
    request<any>('/api/briefing/preferences', { method: 'PUT', body: JSON.stringify(payload) }),

  // Smart Compound Price & News Alerts
  parseNlAlert: (text: string, default_symbol = 'TCS.NS') =>
    request<any>('/api/alerts/parse-nl', { method: 'POST', body: JSON.stringify({ text, default_symbol }) }),
  listAlertRules: () => request<any[]>('/api/alerts/rules'),
  createAlertRule: (payload: { symbol: string; logic_op: 'AND' | 'OR'; conditions: { type: string; threshold: number }[]; message?: string }) =>
    request<any>('/api/alerts/rules', { method: 'POST', body: JSON.stringify(payload) }),
  deleteAlertRule: (id: number) => request<any>(`/api/alerts/rules/${id}`, { method: 'DELETE' }),
  scanAlerts: () => request<any>('/api/alerts/scan', { method: 'POST' }),
  getAlertNotifications: () => request<any>('/api/alerts/notifications'),
  markAllAlertsRead: () => request<any>('/api/alerts/notifications/mark-all-read', { method: 'POST' }),
  clearAlertNotifications: () => request<any>('/api/alerts/notifications/clear', { method: 'DELETE' }),

  // AI Stock Research Copilot & Document Intelligence
  askCopilot: (payload: { message: string; active_symbol?: string; selected_symbols?: string[]; doc_id?: number | null }) =>
    request<any>('/api/copilot/ask', { method: 'POST', body: JSON.stringify(payload) }),
  listCopilotDocs: () => request<any[]>('/api/copilot/documents'),
  getCopilotDoc: (id: number) => request<any>(`/api/copilot/documents/${id}`),
  deleteCopilotDoc: (id: number) => request<any>(`/api/copilot/documents/${id}`, { method: 'DELETE' }),
  uploadCopilotDoc: async (formData: FormData) => {
    const token = getToken()
    const headers: Record<string, string> = {}
    if (token) headers['Authorization'] = `Bearer ${token}`
    const res = await fetch('/api/copilot/documents/upload', { method: 'POST', body: formData, headers, credentials: 'include' })
    if (!res.ok) {
      let msg = `Upload failed (${res.status})`
      try { const e = await res.json(); msg = e.detail || msg } catch { /* ignore */ }
      throw new Error(msg)
    }
    return res.json()
  },

  // AI Bullish vs Bearish Debate Room
  runDebate: (payload: { symbol: string; custom_focus?: string; rounds?: number }) =>
    request<any>('/api/debate/run', { method: 'POST', body: JSON.stringify(payload) }),
  listDebates: () => request<any[]>('/api/debate/history'),
  getDebate: (id: number) => request<any>(`/api/debate/${id}`),

  // Reports
  listReports: () => request<any[]>('/api/reports'),
  generateReport: (symbol: string, include_ml = true) =>
    request<any>('/api/reports/generate', {
      method: 'POST',
      body: JSON.stringify({ symbol, include_ml }),
    }),
  getReport: (id: number) => request<any>(`/api/reports/${id}`),
}
