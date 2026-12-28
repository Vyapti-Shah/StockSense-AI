import React, { useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  LayoutDashboard, Settings, ShieldCheck, LogOut, Camera, CheckCircle2, AlertTriangle, Trash2, KeyRound,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { api } from '../lib/api'

export const Profile: React.FC = () => {
  const { user, setUser, logout } = useAuth()
  const navigate = useNavigate()
  const fileRef = useRef<HTMLInputElement>(null)

  const [form, setForm] = useState({
    first_name: user?.first_name || '',
    last_name: user?.last_name || '',
    company: user?.company || '',
    email: user?.email || '',
    phone: user?.phone || '',
    address: user?.address || '',
    country: user?.country || 'India',
    city: user?.city || '',
    state: user?.state || '',
    zip_code: user?.zip_code || '',
    avatar_url: user?.avatar_url || '',
  })
  const [prefs, setPrefs] = useState({
    default_exchange: user?.preferences?.default_exchange || 'NSE',
    risk_profile: user?.preferences?.risk_profile || 'Moderate',
    email_alerts: user?.preferences?.email_alerts ?? true,
    chart_mode: user?.preferences?.chart_mode || 'candlestick',
  })

  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')
  const [saving, setSaving] = useState(false)

  // Security password form
  const [pwOpen, setPwOpen] = useState(false)
  const [curPw, setCurPw] = useState('')
  const [newPw, setNewPw] = useState('')
  const [confPw, setConfPw] = useState('')
  const [pwMsg, setPwMsg] = useState('')
  const [pwErr, setPwErr] = useState('')

  // Delete confirmation
  const [confirmDel, setConfirmDel] = useState(false)

  const handleAvatar = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    if (file.size > 240_000) {
      setErr('Please choose an image smaller than 240 KB.')
      return
    }
    const reader = new FileReader()
    reader.onload = () => setForm((f) => ({ ...f, avatar_url: String(reader.result || '') }))
    reader.readAsDataURL(file)
  }

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setMsg('')
    setErr('')
    try {
      const res = await api.updateProfile({ ...form, preferences: prefs })
      setUser(res.user)
      setMsg('Profile & account preferences saved successfully.')
    } catch (e: any) {
      setErr(e.message || 'Could not update profile.')
    } finally {
      setSaving(false)
    }
  }

  const handlePasswordChange = async (e: React.FormEvent) => {
    e.preventDefault()
    setPwMsg('')
    setPwErr('')
    try {
      await api.changePassword({ current_password: curPw, new_password: newPw, confirm_password: confPw })
      setPwMsg('Password updated with Argon2id encryption.')
      setCurPw(''); setNewPw(''); setConfPw('')
    } catch (e: any) {
      setPwErr(e.message || 'Failed to change password.')
    }
  }

  const handleDelete = async () => {
    await api.deleteAccount()
    await logout()
    navigate('/signup')
  }

  const initials = (user?.full_name || 'U').split(' ').map((x) => x[0]).join('').slice(0, 2).toUpperCase()

  return (
    /* Deep dark-emerald fintech Settings layout matching Image 3 */
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 min-h-[76vh]">
      {/* Left Emerald Sidebar */}
      <aside className="lg:col-span-3 xl:col-span-2 rounded-2xl border border-emerald-900/50 bg-gradient-to-b from-[#061813] to-[#040d0a] p-4 flex flex-col justify-between">
        <div className="space-y-1.5">
          <div className="text-[10px] font-bold uppercase tracking-widest text-emerald-400/80 px-2 mb-3">
            Account Space
          </div>
          <button
            onClick={() => navigate('/dashboard')}
            className="w-full px-3 py-2.5 rounded-xl text-xs font-medium text-slate-300 hover:bg-emerald-900/30 flex items-center gap-2.5 transition"
          >
            <LayoutDashboard className="w-4 h-4 text-emerald-400" /> Personal Dashboard
          </button>
          <button className="w-full px-3 py-2.5 rounded-xl text-xs font-semibold bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 flex items-center gap-2.5">
            <Settings className="w-4 h-4" /> Profile &amp; Settings
          </button>
          <button
            onClick={() => navigate('/portfolio')}
            className="w-full px-3 py-2.5 rounded-xl text-xs font-medium text-slate-300 hover:bg-emerald-900/30 flex items-center gap-2.5 transition"
          >
            <ShieldCheck className="w-4 h-4 text-emerald-400" /> Portfolio &amp; Risk
          </button>
        </div>

        <div className="pt-6 border-t border-emerald-900/40 space-y-3">
          <div className="flex items-center gap-2.5 px-1">
            {form.avatar_url ? (
              <img src={form.avatar_url} alt="Avatar" className="w-9 h-9 rounded-full object-cover border border-emerald-500/40" />
            ) : (
              <div className="w-9 h-9 rounded-full bg-emerald-500/20 border border-emerald-500/40 flex items-center justify-center text-xs font-bold text-emerald-300">
                {initials}
              </div>
            )}
            <div className="min-w-0">
              <div className="text-xs font-semibold text-white truncate">{user?.full_name}</div>
              <div className="text-[10px] text-emerald-400/80 truncate">UID #{user?.user_id || user?.id}</div>
            </div>
          </div>
          <button
            onClick={async () => { await logout(); navigate('/login') }}
            className="w-full py-2 rounded-xl border border-slate-700 hover:border-rose-500/50 hover:text-rose-300 text-xs text-slate-300 flex items-center justify-center gap-1.5 transition"
          >
            <LogOut className="w-3.5 h-3.5" /> Logout
          </button>
        </div>
      </aside>

      {/* Main Profile Content */}
      <div className="lg:col-span-9 xl:col-span-10 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-bold text-white">Settings</h1>
            <p className="text-xs text-slate-400">Manage your account information, security, and personalized StockSense AI preferences.</p>
          </div>
          <div className="flex items-center gap-2">
            <span className="px-3 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs font-medium">
              ● Account Active
            </span>
            <span className="px-3 py-1.5 rounded-full bg-slate-900 border border-slate-700 text-slate-300 text-[11px] font-mono">
              Member since {user?.created_at?.slice(0, 10) || '—'}
            </span>
          </div>
        </div>

        {/* Personal Information Card (Image 3 style) */}
        <form onSubmit={saveProfile} className="rounded-2xl border border-emerald-900/50 bg-[#061310] p-6 space-y-5">
          <h2 className="text-base font-semibold text-white">Personal Information</h2>

          <div className="flex items-center gap-4">
            {form.avatar_url ? (
              <img src={form.avatar_url} alt="Avatar" className="w-16 h-16 rounded-full object-cover border-2 border-emerald-500/40" />
            ) : (
              <div className="w-16 h-16 rounded-full bg-emerald-500/15 border-2 border-emerald-500/40 flex items-center justify-center text-xl font-bold text-emerald-300">
                {initials}
              </div>
            )}
            <button
              type="button"
              onClick={() => fileRef.current?.click()}
              className="px-3 py-1.5 rounded-lg border border-emerald-700/60 hover:bg-emerald-900/40 text-xs text-emerald-200 flex items-center gap-1.5 transition"
            >
              <Camera className="w-3.5 h-3.5" /> Change Picture
            </button>
            <input ref={fileRef} type="file" accept="image/*" onChange={handleAvatar} className="hidden" />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {[
              { key: 'first_name', label: 'First Name', placeholder: 'Enter first name' },
              { key: 'last_name', label: 'Last Name', placeholder: 'Enter last name' },
              { key: 'company', label: 'Company / Role', placeholder: 'Enter company name' },
              { key: 'email', label: 'Email Address', placeholder: 'Enter email', type: 'email' },
              { key: 'phone', label: 'Phone Number', placeholder: '+91 ...' },
              { key: 'address', label: 'Address', placeholder: 'Enter address' },
              { key: 'country', label: 'Country', placeholder: 'India' },
              { key: 'city', label: 'City', placeholder: 'Mumbai' },
              { key: 'state', label: 'State', placeholder: 'Maharashtra' },
              { key: 'zip_code', label: 'ZIP / PIN Code', placeholder: '400001' },
            ].map((f) => (
              <div key={f.key}>
                <label className="block text-[10px] text-emerald-400/80 uppercase tracking-wider mb-1">{f.label}</label>
                <input
                  type={f.type || 'text'}
                  value={(form as any)[f.key]}
                  onChange={(e) => setForm({ ...form, [f.key]: e.target.value })}
                  placeholder={f.placeholder}
                  className="w-full px-3.5 py-2.5 rounded-lg bg-[#091c17] border border-emerald-900/70 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-emerald-400"
                />
              </div>
            ))}
          </div>

          {/* Account Preferences */}
          <div className="pt-4 border-t border-emerald-900/40">
            <h3 className="text-sm font-semibold text-white mb-3">Account Preferences</h3>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="block text-[10px] text-slate-400 uppercase mb-1">Default Exchange</label>
                <select
                  value={prefs.default_exchange}
                  onChange={(e) => setPrefs({ ...prefs, default_exchange: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg bg-[#091c17] border border-emerald-900/70 text-xs text-white"
                >
                  <option value="NSE">NSE (National Stock Exchange)</option>
                  <option value="BSE">BSE (Bombay Stock Exchange)</option>
                </select>
              </div>
              <div>
                <label className="block text-[10px] text-slate-400 uppercase mb-1">Risk Profile</label>
                <select
                  value={prefs.risk_profile}
                  onChange={(e) => setPrefs({ ...prefs, risk_profile: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg bg-[#091c17] border border-emerald-900/70 text-xs text-white"
                >
                  <option value="Conservative">Conservative</option>
                  <option value="Moderate">Moderate</option>
                  <option value="Aggressive">Aggressive</option>
                </select>
              </div>
              <label className="flex items-center gap-2 text-xs text-slate-200 pt-5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={prefs.email_alerts}
                  onChange={(e) => setPrefs({ ...prefs, email_alerts: e.target.checked })}
                  className="accent-emerald-500 w-4 h-4"
                />
                Enable Smart Alert Notifications
              </label>
            </div>
          </div>

          {msg && (
            <div className="text-xs text-emerald-300 flex items-center gap-2 bg-emerald-500/10 border border-emerald-500/30 rounded-lg px-3 py-2">
              <CheckCircle2 className="w-4 h-4" /> {msg}
            </div>
          )}
          {err && (
            <div className="text-xs text-rose-300 flex items-center gap-2 bg-rose-500/10 border border-rose-500/30 rounded-lg px-3 py-2">
              <AlertTriangle className="w-4 h-4" /> {err}
            </div>
          )}

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={saving}
              className="px-6 py-2.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-[#04110d] font-bold text-xs transition"
            >
              {saving ? 'Saving...' : 'Save Changes'}
            </button>
          </div>
        </form>

        {/* Bottom Cards: Security & Account Status / Deletion (Image 3!) */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div className="rounded-2xl border border-emerald-900/50 bg-[#061310] p-5 space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-sm font-bold text-white flex items-center gap-2"><KeyRound className="w-4 h-4 text-emerald-400" /> Security</h3>
                <p className="text-xs text-slate-400 mt-0.5">Protected with Argon2id hashing &amp; HttpOnly JWT cookies.</p>
              </div>
              <button
                type="button"
                onClick={() => setPwOpen(!pwOpen)}
                className="px-3.5 py-2 rounded-lg bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-semibold hover:bg-emerald-500/25"
              >
                Set a new password
              </button>
            </div>
            {pwOpen && (
              <form onSubmit={handlePasswordChange} className="space-y-2.5 pt-2 border-t border-emerald-900/40">
                <input type="password" required value={curPw} onChange={(e) => setCurPw(e.target.value)} placeholder="Current password" className="w-full px-3 py-2 rounded bg-[#091c17] border border-emerald-900/70 text-xs text-white" />
                <input type="password" required value={newPw} onChange={(e) => setNewPw(e.target.value)} placeholder="New password (8+ chars, letter + number)" className="w-full px-3 py-2 rounded bg-[#091c17] border border-emerald-900/70 text-xs text-white" />
                <input type="password" required value={confPw} onChange={(e) => setConfPw(e.target.value)} placeholder="Confirm new password" className="w-full px-3 py-2 rounded bg-[#091c17] border border-emerald-900/70 text-xs text-white" />
                {pwErr && <div className="text-xs text-rose-300">{pwErr}</div>}
                {pwMsg && <div className="text-xs text-emerald-300">{pwMsg}</div>}
                <button type="submit" className="px-4 py-1.5 rounded bg-emerald-600 text-white text-xs font-semibold">Update Password</button>
              </form>
            )}
          </div>

          <div className="rounded-2xl border border-emerald-900/50 bg-[#061310] p-5 flex flex-col justify-between gap-3">
            <div>
              <h3 className="text-sm font-bold text-white">Danger Zone — Account Isolation</h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Deleting your account permanently removes your isolated watchlists, portfolio, transactions, alerts, chats &amp; reports.
              </p>
            </div>
            {!confirmDel ? (
              <button
                onClick={() => setConfirmDel(true)}
                className="self-start px-4 py-2 rounded-lg border border-rose-500/40 text-rose-300 hover:bg-rose-500/10 text-xs font-semibold flex items-center gap-1.5"
              >
                <Trash2 className="w-3.5 h-3.5" /> Delete Account
              </button>
            ) : (
              <div className="flex items-center gap-2">
                <button onClick={handleDelete} className="px-4 py-2 rounded-lg bg-rose-600 text-white text-xs font-bold">
                  Confirm Permanent Delete
                </button>
                <button onClick={() => setConfirmDel(false)} className="px-3 py-2 rounded-lg bg-slate-800 text-slate-300 text-xs">
                  Cancel
                </button>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
