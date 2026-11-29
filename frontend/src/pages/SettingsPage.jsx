import { useState } from 'react'
import { Check, Eye, EyeOff, KeyRound, LoaderCircle, LockKeyhole, ShieldCheck, Sparkles, Sun, Moon, Monitor, Palette, UserRound, ExternalLink, LogOut } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { accountApi } from '../api/account'
import { getApiError } from '../utils/apiErrors'
import { useAuth } from '../auth/AuthContext'
import { useTheme } from '../theme/ThemeContext'

export default function SettingsPage() {
  const [form, setForm] = useState({ current_password: '', new_password: '', confirm_password: '' })
  const [visible, setVisible] = useState({ current: false, next: false, confirm: false })
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const { theme, setTheme } = useTheme()
  const { username, logout } = useAuth()
  const navigate = useNavigate()

  function update(key, value) {
    setForm(current => ({ ...current, [key]: value }))
    setError('')
    setNotice('')
  }

  async function submit(event) {
    event.preventDefault()
    setError('')
    setNotice('')
    if (form.new_password !== form.confirm_password) { setError('Your new passwords do not match.'); return }
    if (form.new_password.length < 8) { setError('Use at least 8 characters for your new password.'); return }
    if (form.current_password === form.new_password) { setError('Choose a password different from your current one.'); return }
    setSaving(true)
    try {
      const response = await accountApi.changePassword({ current_password: form.current_password, new_password: form.new_password })
      setNotice(response.detail || 'Your password has been updated successfully.')
      setForm({ current_password: '', new_password: '', confirm_password: '' })
    } catch (requestError) {
      setError(getApiError(requestError))
    } finally {
      setSaving(false)
    }
  }

  function signOut() {
    logout()
    navigate('/login', { replace: true })
  }

  const field = (key, label, type, autocomplete, value) => (
    <label className="field settings-password-field">
      <span>{label}</span>
      <div className="settings-password-input">
        <input type={visible[type] ? 'text' : 'password'} autoComplete={autocomplete} value={value} minLength={type === 'current' ? undefined : 8} onChange={event => update(key, event.target.value)} required />
        <button type="button" aria-label={visible[type] ? 'Hide password' : 'Show password'} onClick={() => setVisible(current => ({ ...current, [type]: !current[type] }))}>{visible[type] ? <EyeOff size={16} /> : <Eye size={16} />}</button>
      </div>
    </label>
  )

  return (
    <main className="settings-page">
      <header className="settings-page-heading">
        <div><span className="eyebrow">PREFERENCES & SECURITY</span><h1>Settings</h1><p>Manage your appearance and account security.</p></div>
        <span className="settings-heading-icon"><ShieldCheck size={22} /></span>
      </header>

      <div className="settings-layout">
        <aside className="settings-side-card">
          <span className="settings-side-icon"><LockKeyhole size={20} /></span>
          <h2>Account security</h2>
          <p>Protect your account with a strong, unique password. You can update it at any time.</p>
          <div className="settings-side-divider" />
          <div className="settings-security-status"><span><Check size={14} /></span><div><strong>Password protection</strong><small>Managed securely by Birhan</small></div></div>
        </aside>

        <section className="settings-main-card">
          <div className="settings-card-heading">
            <div><span className="eyebrow">SIGN-IN</span><h2>Change password</h2><p>Enter your current password, then choose a new one.</p></div>
            <span className="settings-card-icon"><KeyRound size={19} /></span>
          </div>
          <form onSubmit={submit}>
            {field('current_password', 'Current password', 'current', 'current-password', form.current_password)}
            <div className="settings-password-divider" />
            {field('new_password', 'New password', 'next', 'new-password', form.new_password)}
            {field('confirm_password', 'Confirm new password', 'confirm', 'new-password', form.confirm_password)}
            <div className="settings-password-hint"><Sparkles size={14} /><span>Use at least 8 characters and avoid reusing passwords from other sites.</span></div>
            {error && <div className="form-error" role="alert">{error}</div>}
            {notice && <div className="success-notice" role="status"><Check size={15} />{notice}</div>}
            <div className="settings-form-footer"><span><ShieldCheck size={14} /> Your password is handled securely.</span><button className="button button-primary" type="submit" disabled={saving}>{saving ? <LoaderCircle className="spin" size={15} /> : <Check size={15} />}{saving ? 'Updating…' : 'Update password'}</button></div>
          </form>
        </section>
      </div>

      <div className="settings-extra-grid">
        <section className="settings-section-card">
          <div className="settings-section-heading"><span><Palette size={17} /></span><div><h2>Appearance</h2></div></div>
          <p>Choose how Birhan looks. System follows your device preference.</p>
          <div className="settings-theme-options" role="group" aria-label="Theme preference">
            <button type="button" className="settings-theme-option" aria-pressed={theme === 'light'} onClick={() => setTheme('light')}><Sun size={14} /> Light</button>
            <button type="button" className="settings-theme-option" aria-pressed={theme === 'dark'} onClick={() => setTheme('dark')}><Moon size={14} /> Dark</button>
            <button type="button" className="settings-theme-option" aria-pressed={theme === 'system'} onClick={() => setTheme('system')}><Monitor size={14} /> System</button>
          </div>
        </section>

        <section className="settings-section-card">
          <div className="settings-section-heading"><span><UserRound size={17} /></span><div><h2>Account</h2></div></div>
          <p>Manage your personal information and sign-in session.</p>
          <div className="settings-account-row"><div><strong>Username</strong><small>{username || 'Your Birhan account'}</small></div><Link className="settings-link-button" to="/profile">Profile <ExternalLink size={13} /></Link></div>
          <div className="settings-account-row"><div><strong>Session</strong><small>Sign out of this device</small></div><button className="settings-signout-button" type="button" onClick={signOut}><LogOut size={13} /> Sign out</button></div>
        </section>
      </div>
    </main>
  )
}
