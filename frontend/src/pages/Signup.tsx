import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Eye, EyeOff, CheckCircle2, AlertCircle, TrendingUp } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

function getStrength(pw: string) {
  let score = 0
  if (pw.length >= 8) score++
  if (/[A-Z]/.test(pw)) score++
  if (/[a-z]/.test(pw)) score++
  if (/\d/.test(pw)) score++
  if (/[^A-Za-z0-9]/.test(pw)) score++
  if (score <= 2) return { label: 'Weak', color: 'bg-rose-500', pct: 30 }
  if (score <= 3) return { label: 'Fair', color: 'bg-amber-500', pct: 60 }
  return { label: 'Strong', color: 'bg-emerald-500', pct: 100 }
}

export const Signup: React.FC = () => {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [terms, setTerms] = useState(true)
  const [showPw, setShowPw] = useState(false)
  const [error, setError] = useState('')
  const [oauthNote, setOauthNote] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const strength = getStrength(password)

  const onSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    if (!fullName.trim()) return setError('Please enter your full name.')
    if (!terms) return setError('You must agree to the Terms & Conditions.')
    if (password !== confirmPassword) return setError('Passwords do not match.')
    setSubmitting(true)
    try {
      await register({
        full_name: fullName.trim(),
        email: email.trim(),
        password,
        confirm_password: confirmPassword,
        terms_accepted: terms,
      })
      navigate('/dashboard')
    } catch (err: any) {
      setError(err.message || 'Registration failed.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="min-h-[82vh] flex items-center justify-center px-4 py-10">
      {/* Minimal deep-navy card matching Image 1 */}
      <div
        className="w-full max-w-[460px] rounded-2xl p-8 sm:p-10 shadow-2xl border border-blue-900/40"
        style={{
          background: 'radial-gradient(circle at top left, rgba(22, 42, 94, 0.92), rgba(7, 17, 46, 0.97) 65%)',
        }}
      >
        <div className="flex items-center gap-2 mb-6">
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500 to-cyan-400 flex items-center justify-center">
            <TrendingUp className="w-4 h-4 text-white" />
          </div>
          <span className="text-sm font-bold text-white tracking-tight">StockSense <span className="text-cyan-400">AI</span></span>
        </div>

        <h1 className="text-3xl font-bold text-white tracking-tight">Create an account</h1>
        <p className="text-xs text-slate-300 mt-2 mb-7">
          Already have an account?{' '}
          <Link to="/login" className="text-blue-400 underline hover:text-blue-300">
            login
          </Link>
        </p>

        <form onSubmit={onSubmit} className="space-y-4">
          <input
            type="text"
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="Full Name"
            className="w-full px-4 py-3 rounded-lg bg-transparent border border-slate-500/70 text-sm text-white placeholder-slate-400 focus:outline-none focus:border-blue-400 transition"
          />

          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="Email"
            className="w-full px-4 py-3 rounded-lg bg-transparent border border-slate-500/70 text-sm text-white placeholder-slate-400 focus:outline-none focus:border-blue-400 transition"
          />

          <div className="relative">
            <input
              type={showPw ? 'text' : 'password'}
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your Password (min 8 chars, letter + number)"
              className="w-full px-4 pr-11 py-3 rounded-lg bg-transparent border border-slate-500/70 text-sm text-white placeholder-slate-400 focus:outline-none focus:border-blue-400 transition"
            />
            <button
              type="button"
              onClick={() => setShowPw(!showPw)}
              className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white"
            >
              {showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
            </button>
          </div>

          {password && (
            <div className="space-y-1">
              <div className="h-1.5 rounded-full bg-slate-800 overflow-hidden">
                <div className={`h-full transition-all ${strength.color}`} style={{ width: `${strength.pct}%` }} />
              </div>
              <div className="text-[11px] text-slate-300 flex justify-between">
                <span>Password strength: <strong>{strength.label}</strong></span>
                <span className="text-slate-400">Argon2id encrypted</span>
              </div>
            </div>
          )}

          <input
            type={showPw ? 'text' : 'password'}
            required
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            placeholder="Confirm Password"
            className="w-full px-4 py-3 rounded-lg bg-transparent border border-slate-500/70 text-sm text-white placeholder-slate-400 focus:outline-none focus:border-blue-400 transition"
          />

          <label className="flex items-center gap-2.5 text-xs text-slate-300 cursor-pointer pt-1">
            <input
              type="checkbox"
              checked={terms}
              onChange={(e) => setTerms(e.target.checked)}
              className="w-4 h-4 rounded accent-blue-500"
            />
            <span>
              I agree to the{' '}
              <span className="text-blue-400 underline">Terms &amp; Conditions</span>
            </span>
          </label>

          {error && (
            <div className="flex items-center gap-2 text-xs text-rose-300 bg-rose-500/10 border border-rose-500/30 rounded-lg px-3 py-2">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full py-3 rounded-lg text-sm font-semibold text-white transition shadow-lg shadow-blue-600/30 disabled:opacity-60"
            style={{ background: 'linear-gradient(180deg, #3b82f6 0%, #1d4ed8 100%)' }}
          >
            {submitting ? 'Creating account...' : 'Create account'}
          </button>
        </form>

        <div className="flex items-center gap-3 my-6">
          <div className="flex-1 h-px bg-slate-600/60" />
          <span className="text-[11px] text-slate-300">Or Register with</span>
          <div className="flex-1 h-px bg-slate-600/60" />
        </div>

        <div className="grid grid-cols-2 gap-3">
          <button
            type="button"
            onClick={() => setOauthNote('Google OAuth can be enabled by adding GOOGLE_CLIENT_ID in .env.')}
            className="py-2.5 rounded-lg border border-slate-500/70 hover:border-blue-400 text-xs font-medium text-white flex items-center justify-center gap-2 transition"
          >
            <span className="font-bold text-amber-300">G</span> Google
          </button>
          <button
            type="button"
            onClick={() => setOauthNote('Apple Sign-In can be enabled by adding Apple OAuth credentials in .env.')}
            className="py-2.5 rounded-lg border border-slate-500/70 hover:border-blue-400 text-xs font-medium text-white flex items-center justify-center gap-2 transition"
          >
            <span></span> Apple
          </button>
        </div>

        {oauthNote && (
          <div className="mt-3 text-[11px] text-blue-200 bg-blue-900/40 border border-blue-700/40 rounded-lg px-3 py-2 flex items-center gap-2">
            <CheckCircle2 className="w-3.5 h-3.5 shrink-0 text-blue-300" />
            <span>{oauthNote}</span>
          </div>
        )}
      </div>
    </div>
  )
}
