import React, { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Mail, Lock, Eye, EyeOff, AlertCircle, CheckCircle2, X } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { api } from '../lib/api'

export const Login: React.FC = () => {
  const { login, demoLogin } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const redirectTo = (location.state as any)?.from || '/dashboard'

  const [mode, setMode] = useState<'login' | 'forgot' | 'reset'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [remember, setRemember] = useState(false)
  const [showPw, setShowPw] = useState(false)
  const [error, setError] = useState('')
  const [info, setInfo] = useState('')
  const [resetToken, setResetToken] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const loggedUser = await login(email.trim(), password, remember)
      const savedRoute = loggedUser?.workspace_state?.last_route
      const target = (location.state as any)?.from || (savedRoute && !['/login', '/signup'].includes(savedRoute) ? savedRoute : '/dashboard')
      navigate(target, { replace: true })
    } catch (err: any) {
      setError(err.message || 'Invalid email or password.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleDemo = async () => {
    setError('')
    setSubmitting(true)
    try {
      const loggedUser = await demoLogin()
      const savedRoute = loggedUser?.workspace_state?.last_route
      const target = savedRoute && !['/login', '/signup'].includes(savedRoute) ? savedRoute : '/dashboard'
      navigate(target, { replace: true })
    } catch (err: any) {
      setError(err.message || 'Demo login failed.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleForgot = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setInfo('')
    setSubmitting(true)
    try {
      const res = await api.authForgotPassword(email.trim())
      setInfo(res.message)
      if (res.dev_reset_token) {
        setResetToken(res.dev_reset_token)
        setMode('reset')
      }
    } catch (err: any) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setInfo('')
    if (newPassword !== confirmPassword) return setError('Passwords do not match.')
    setSubmitting(true)
    try {
      await api.authResetPassword({ token: resetToken, new_password: newPassword, confirm_password: confirmPassword })
      setInfo('Password reset successful! You can now log in with your new password.')
      setMode('login')
      setPassword('')
    } catch (err: any) {
      setError(err.message)
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-[82vh] flex items-center justify-center px-4 py-10">
      {/* Dark emerald Smarkets-inspired Login card matching Image 2 */}
      <div className="w-full max-w-[430px] rounded-2xl bg-[#141715] border border-slate-700/60 shadow-2xl overflow-hidden">
        <div className="p-8 relative">
          <button
            onClick={() => navigate('/')}
            className="absolute top-5 right-5 text-slate-400 hover:text-white transition"
            title="Close"
          >
            <X className="w-5 h-5" />
          </button>

          <h1 className="text-3xl font-extrabold text-white tracking-tight mb-7">
            {mode === 'login' ? 'Log in' : mode === 'forgot' ? 'Forgot password' : 'Reset password'}
          </h1>

          {mode === 'login' && (
            <form onSubmit={handleLogin} className="space-y-5">
              <div>
                <label className="block text-[11px] font-bold tracking-wider uppercase text-[#00b074] mb-1.5">
                  Email
                </label>
                <div className="relative">
                  <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                  <input
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="Email"
                    className="w-full pl-10 pr-3 py-3 rounded bg-[#1b1f1c] border border-slate-600/80 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-[#00b074]"
                  />
                </div>
              </div>

              <div>
                <label className="block text-[11px] font-bold tracking-wider uppercase text-[#00b074] mb-1.5">
                  Password
                </label>
                <div className="relative">
                  <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                  <input
                    type={showPw ? 'text' : 'password'}
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Password"
                    className="w-full pl-10 pr-11 py-3 rounded bg-[#1b1f1c] border border-slate-600/80 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-[#00b074]"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPw(!showPw)}
                    className="absolute right-3.5 top-1/2 -translate-y-1/2 text-[#00b074] hover:text-emerald-300"
                  >
                    {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
                <div className="text-right mt-1.5">
                  <button
                    type="button"
                    onClick={() => { setMode('forgot'); setError(''); setInfo('') }}
                    className="text-xs text-[#00b074] hover:underline"
                  >
                    Forgot password?
                  </button>
                </div>
              </div>

              <div className="flex items-center justify-between pt-1">
                <span className="text-xs text-slate-200">Remember me on this device</span>
                <button
                  type="button"
                  onClick={() => setRemember(!remember)}
                  className={`w-11 h-6 rounded-full transition-colors p-0.5 ${remember ? 'bg-[#00b074]' : 'bg-slate-600'}`}
                >
                  <div className={`w-5 h-5 rounded-full bg-white transition-transform ${remember ? 'translate-x-5' : 'translate-x-0'}`} />
                </button>
              </div>

              {error && (
                <div className="flex items-center gap-2 text-xs text-rose-300 bg-rose-500/10 border border-rose-500/30 rounded px-3 py-2">
                  <AlertCircle className="w-4 h-4 shrink-0" />
                  <span>{error}</span>
                </div>
              )}
              {info && (
                <div className="flex items-center gap-2 text-xs text-emerald-300 bg-emerald-500/10 border border-emerald-500/30 rounded px-3 py-2">
                  <CheckCircle2 className="w-4 h-4 shrink-0" />
                  <span>{info}</span>
                </div>
              )}

              <button
                type="submit"
                disabled={submitting}
                className="w-full py-3 rounded font-bold text-sm tracking-wider uppercase text-white bg-[#00b074] hover:bg-[#009963] transition disabled:opacity-60"
              >
                {submitting ? 'Logging in...' : 'LOG IN'}
              </button>

              <button
                type="button"
                onClick={handleDemo}
                className="w-full py-2.5 rounded border border-emerald-500/40 hover:bg-emerald-500/10 text-xs font-semibold text-emerald-300 transition"
              >
                Quick Demo Account (demo@stocksense.ai)
              </button>
            </form>
          )}

          {mode === 'forgot' && (
            <form onSubmit={handleForgot} className="space-y-4">
              <p className="text-xs text-slate-300">Enter your registered email to generate a secure password reset token (30-min expiry).</p>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full px-3.5 py-3 rounded bg-[#1b1f1c] border border-slate-600/80 text-sm text-white focus:outline-none focus:border-[#00b074]"
              />
              {error && <div className="text-xs text-rose-300">{error}</div>}
              {info && <div className="text-xs text-emerald-300">{info}</div>}
              <button type="submit" disabled={submitting} className="w-full py-3 rounded font-bold text-xs uppercase bg-[#00b074] text-white">
                Send Reset Token
              </button>
              <button type="button" onClick={() => setMode('login')} className="w-full text-xs text-slate-400 hover:text-white">
                Back to Log in
              </button>
            </form>
          )}

          {mode === 'reset' && (
            <form onSubmit={handleReset} className="space-y-4">
              {info && <div className="text-xs text-emerald-300 bg-emerald-500/10 border border-emerald-500/30 rounded p-2">{info}</div>}
              <input
                value={resetToken}
                onChange={(e) => setResetToken(e.target.value)}
                placeholder="Reset Token"
                className="w-full px-3 py-2.5 rounded bg-[#1b1f1c] border border-slate-600 text-xs font-mono text-white"
              />
              <input
                type="password"
                required
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="New Password (8+ chars, letter + number)"
                className="w-full px-3 py-2.5 rounded bg-[#1b1f1c] border border-slate-600 text-sm text-white"
              />
              <input
                type="password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Confirm New Password"
                className="w-full px-3 py-2.5 rounded bg-[#1b1f1c] border border-slate-600 text-sm text-white"
              />
              {error && <div className="text-xs text-rose-300">{error}</div>}
              <button type="submit" disabled={submitting} className="w-full py-3 rounded font-bold text-xs uppercase bg-[#00b074] text-white">
                Reset Password
              </button>
              <button type="button" onClick={() => setMode('login')} className="w-full text-xs text-slate-400 hover:text-white">
                Back to Log in
              </button>
            </form>
          )}
        </div>

        <div className="border-t border-slate-800 bg-[#101311] py-4 text-center text-xs text-slate-300">
          New to StockSense AI?{' '}
          <Link to="/signup" className="text-[#00b074] font-semibold hover:underline">
            Sign up
          </Link>
        </div>
      </div>
    </div>
  )
}
