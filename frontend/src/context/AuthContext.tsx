import React, { createContext, useContext, useEffect, useState, useCallback } from 'react'
import { api, setToken } from '../lib/api'
import { AuthUser } from '../lib/types'

export interface FullUser extends AuthUser {
  user_id?: number
  first_name?: string
  last_name?: string
  company?: string
  phone?: string
  address?: string
  country?: string
  city?: string
  state?: string
  zip_code?: string
  avatar_url?: string
  email_verified?: boolean
  preferences?: Record<string, any>
  workspace_state?: Record<string, any>
  created_at?: string
}

interface AuthContextValue {
  user: FullUser | null
  loading: boolean
  refreshUser: () => Promise<void>
  login: (email: string, password: string, remember_me: boolean) => Promise<FullUser>
  register: (payload: { full_name: string; email: string; password: string; confirm_password: string; terms_accepted: boolean }) => Promise<FullUser>
  demoLogin: () => Promise<FullUser>
  logout: () => Promise<void>
  setUser: (u: FullUser | null) => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<FullUser | null>(null)
  const [loading, setLoading] = useState(true)

  const refreshUser = useCallback(async () => {
    try {
      const me = await api.authMe()
      setUser(me)
    } catch {
      setUser(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refreshUser()
  }, [refreshUser])

  const login = async (email: string, password: string, remember_me: boolean) => {
    const res = await api.authLogin({ email, password, remember_me })
    if (res.access_token) setToken(res.access_token)
    setUser(res.user)
    return res.user
  }

  const register = async (payload: { full_name: string; email: string; password: string; confirm_password: string; terms_accepted: boolean }) => {
    const res = await api.authRegister(payload)
    if (res.access_token) setToken(res.access_token)
    setUser(res.user)
    return res.user
  }

  const demoLogin = async () => {
    const res = await api.authDemoLogin()
    if (res.access_token) setToken(res.access_token)
    setUser(res.user)
    return res.user
  }

  const logout = async () => {
    try {
      await api.authLogout()
    } catch {
      /* ignore */
    }
    setToken(null)
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, refreshUser, login, register, demoLogin, logout, setUser }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
