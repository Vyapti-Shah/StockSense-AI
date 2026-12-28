import React, { useEffect, useRef, useState } from 'react'
import { BrowserRouter, Routes, Route, useLocation } from 'react-router-dom'
import { api } from './lib/api'
import { AuthProvider, useAuth } from './context/AuthContext'
import { WorkspaceProvider, useWorkspace } from './context/WorkspaceContext'
import { ProtectedRoute } from './components/ProtectedRoute'
import { Layout } from './components/Layout'
import { Dashboard } from './pages/Dashboard'
import { PersonalDashboard } from './pages/PersonalDashboard'
import { Analysis } from './pages/Analysis'
import { News } from './pages/News'
import { Predictions } from './pages/Predictions'
import { Chatbot } from './pages/Chatbot'
import { Compare } from './pages/Compare'
import { Portfolio } from './pages/Portfolio'
import { Reports } from './pages/Reports'
import { Screener } from './pages/Screener'
import { Login } from './pages/Login'
import { Signup } from './pages/Signup'
import { Profile } from './pages/Profile'
import { Briefing } from './pages/Briefing'
import { DebateRoom } from './pages/DebateRoom'
import { Copilot } from './pages/Copilot'
import { Alerts } from './pages/Alerts'

const AppShell: React.FC = () => {
  const { user, setUser } = useAuth()
  const { state: ws, ready: wsReady, updateWorkspace } = useWorkspace()
  const location = useLocation()
  const [selectedSymbol, setSelectedSymbolState] = useState('RELIANCE.NS')
  const [overview, setOverview] = useState<any>(null)
  const restoredForUserRef = useRef<number | null>(null)

  const setSelectedSymbol = (sym: string) => {
    setSelectedSymbolState(sym)
    if (user) updateWorkspace({ selected_symbol: sym })
  }

  const loadOverview = () => api.getOverview().then(setOverview).catch(() => {})

  useEffect(() => {
    loadOverview()
  }, [])

  // Restore last selected stock automatically when a user signs in / switches account
  useEffect(() => {
    if (!wsReady) return
    if (!user) {
      restoredForUserRef.current = null
      return
    }
    const uid = user.user_id || user.id
    if (restoredForUserRef.current !== uid) {
      restoredForUserRef.current = uid
      if (ws.selected_symbol) {
        setSelectedSymbolState(ws.selected_symbol)
      }
    }
  }, [user, wsReady, ws.selected_symbol])

  // Save current route per authenticated user so next login returns straight to where they left off
  useEffect(() => {
    if (!user || !wsReady) return
    if (location.pathname === '/login' || location.pathname === '/signup') return
    updateWorkspace({ last_route: location.pathname })
  }, [user, wsReady, location.pathname, updateWorkspace])

  // Record recently viewed stock per authenticated user_id
  useEffect(() => {
    if (user && selectedSymbol && !selectedSymbol.startsWith('^')) {
      api.trackRecentlyViewed(selectedSymbol).catch(() => {})
    }
  }, [user, selectedSymbol])

  return (
    <Layout
      selectedSymbol={selectedSymbol}
      onSelectSymbol={setSelectedSymbol}
      tickerTape={overview?.ticker_tape || []}
      user={user}
    >
      <Routes>
        <Route
          path="/"
          element={
            <Dashboard
              selectedSymbol={selectedSymbol}
              onSelectSymbol={setSelectedSymbol}
              overview={overview}
              onRefreshOverview={loadOverview}
            />
          }
        />
        <Route path="/login" element={<Login />} />
        <Route path="/signup" element={<Signup />} />
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute>
              <PersonalDashboard
                selectedSymbol={selectedSymbol}
                onSelectSymbol={setSelectedSymbol}
                overview={overview}
              />
            </ProtectedRoute>
          }
        />
        <Route
          path="/briefing"
          element={
            <ProtectedRoute>
              <Briefing onSelectSymbol={setSelectedSymbol} />
            </ProtectedRoute>
          }
        />
        <Route
          path="/profile"
          element={
            <ProtectedRoute>
              <Profile />
            </ProtectedRoute>
          }
        />
        <Route
          path="/analysis"
          element={
            <Analysis
              selectedSymbol={selectedSymbol}
              onSelectSymbol={setSelectedSymbol}
              overview={overview}
            />
          }
        />
        <Route path="/news" element={<News selectedSymbol={selectedSymbol} />} />
        <Route
          path="/forecast"
          element={
            <Predictions
              selectedSymbol={selectedSymbol}
              onSelectSymbol={setSelectedSymbol}
              overview={overview}
            />
          }
        />
        <Route
          path="/copilot"
          element={
            <Copilot
              selectedSymbol={selectedSymbol}
              onSelectSymbol={setSelectedSymbol}
              overview={overview}
            />
          }
        />
        <Route path="/chat" element={<Chatbot selectedSymbol={selectedSymbol} onSelectSymbol={setSelectedSymbol} />} />
        <Route
          path="/debate"
          element={
            <DebateRoom
              selectedSymbol={selectedSymbol}
              onSelectSymbol={setSelectedSymbol}
              overview={overview}
            />
          }
        />
        <Route path="/compare" element={<Compare overview={overview} />} />
        <Route
          path="/portfolio"
          element={
            <Portfolio
              user={user}
              onAuthChange={setUser}
              onSelectSymbol={setSelectedSymbol}
              overview={overview}
            />
          }
        />
        <Route
          path="/alerts"
          element={
            <ProtectedRoute>
              <Alerts overview={overview} onSelectSymbol={setSelectedSymbol} />
            </ProtectedRoute>
          }
        />
        <Route
          path="/reports"
          element={
            <Reports
              selectedSymbol={selectedSymbol}
              onSelectSymbol={setSelectedSymbol}
              overview={overview}
            />
          }
        />
        <Route path="/screener" element={<Screener onSelectSymbol={setSelectedSymbol} />} />
      </Routes>
    </Layout>
  )
}

export function App() {
  return (
    <AuthProvider>
      <WorkspaceProvider>
        <BrowserRouter>
          <AppShell />
        </BrowserRouter>
      </WorkspaceProvider>
    </AuthProvider>
  )
}

export default App
