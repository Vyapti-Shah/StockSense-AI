import React, { createContext, useContext, useEffect, useRef, useState, useCallback } from 'react'
import { useAuth } from './AuthContext'
import { api } from '../lib/api'

export interface WorkspaceState {
  last_route?: string
  selected_symbol?: string
  analysis_tab?: 'fundamentals' | 'technicals' | 'financials' | 'anomalies'
  chart_period?: string
  chart_mode?: 'candlestick' | 'area'
  show_sma?: boolean
  compare_a?: string
  compare_b?: string
  compare_period?: string
  forecast_horizon?: number
  screener_query?: string
  copilot_doc_id?: number | null
  news_scope?: string
  news_filter?: string
  debate_symbol?: string
  debate_focus?: string
  last_conversation_id?: number | null
}

interface WorkspaceContextValue {
  state: WorkspaceState
  ready: boolean
  updateWorkspace: (patch: Partial<WorkspaceState>) => void
}

const WorkspaceContext = createContext<WorkspaceContextValue | null>(null)

export const WorkspaceProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, loading } = useAuth()
  const [state, setState] = useState<WorkspaceState>({})
  const [ready, setReady] = useState(false)
  const pendingRef = useRef<Partial<WorkspaceState>>({})
  const timerRef = useRef<any>(null)
  const activeUserIdRef = useRef<number | null>(null)

  // Hydrate isolated workspace state whenever a user logs in / switches
  useEffect(() => {
    if (loading) return
    if (!user) {
      activeUserIdRef.current = null
      pendingRef.current = {}
      setState({})
      setReady(true)
      return
    }
    const uid = user.user_id || user.id
    if (activeUserIdRef.current !== uid) {
      activeUserIdRef.current = uid
      pendingRef.current = {}
      if (user.workspace_state && Object.keys(user.workspace_state).length > 0) {
        setState(user.workspace_state)
        setReady(true)
      } else {
        setReady(false)
        api.getWorkspaceState()
          .then((ws) => setState(ws || {}))
          .catch(() => setState({}))
          .finally(() => setReady(true))
      }
    }
  }, [user, loading])

  const flush = useCallback(() => {
    if (!activeUserIdRef.current) return
    const patch = { ...pendingRef.current }
    if (!Object.keys(patch).length) return
    pendingRef.current = {}
    api.saveWorkspaceState(patch).catch(() => {})
  }, [])

  useEffect(() => {
    const onBeforeUnload = () => flush()
    window.addEventListener('beforeunload', onBeforeUnload)
    return () => {
      window.removeEventListener('beforeunload', onBeforeUnload)
      if (timerRef.current) clearTimeout(timerRef.current)
    }
  }, [flush])

  const updateWorkspace = useCallback((patch: Partial<WorkspaceState>) => {
    setState((prev) => {
      let changed = false
      for (const k of Object.keys(patch) as (keyof WorkspaceState)[]) {
        if (prev[k] !== patch[k]) {
          changed = true
          break
        }
      }
      if (!changed) return prev
      const next = { ...prev, ...patch }
      if (activeUserIdRef.current) {
        pendingRef.current = { ...pendingRef.current, ...patch }
        if (timerRef.current) clearTimeout(timerRef.current)
        timerRef.current = setTimeout(flush, 450)
      }
      return next
    })
  }, [flush])

  return (
    <WorkspaceContext.Provider value={{ state, ready, updateWorkspace }}>
      {children}
    </WorkspaceContext.Provider>
  )
}

export function useWorkspace() {
  const ctx = useContext(WorkspaceContext)
  if (!ctx) throw new Error('useWorkspace must be used inside WorkspaceProvider')
  return ctx
}
