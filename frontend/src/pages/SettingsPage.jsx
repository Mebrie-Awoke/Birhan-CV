import { useState } from 'react'
import { Check, CreditCard, Eye, EyeOff, KeyRound, LoaderCircle, LockKeyhole, LogOut, ShieldCheck, UserRound, ArrowUpRight } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { accountApi } from '../api/account'
import { getApiError } from '../utils/apiErrors'
import { useAuth } from '../auth/AuthContext'

export default function SettingsPage() {
  const [form, setForm] = useState({ current_password: '', new_password: '', confirm_password: '' })
  const [visible, setVisible] = useState({ current: false, next: false, confirm: false })
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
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
    <main className="settings-page settings-hub">
      <header className="settings-page-heading">
        <div><span className="eyebrow">YOUR ACCOUNT</span><h1>Settings</h1><p>Manage your account details, security, and subscription.</p></div>
        <span className="settings-heading-icon"><ShieldCheck size={22} /></span>
      </header>

      <section className="settings-overview-card">
        <div className="settings-overview-avatar"><UserRound size={22} /></div>
        <div className="settings-overview-identity"><span className="eyebrow">SIGNED IN AS</span><strong>{username || 'Birhan user'}</strong><small>Your personal Birhan account</small></div>
        <Link className="settings-overview-link" to="/profile">Edit profile <ArrowUpRight size={15} /></Link>
      </section>

      <div className="settings-hub-grid">
        <section className="settings-hub-card settings-security-card">
          <div className="settings-hub-card-heading">
            <span className="settings-hub-icon"><LockKeyhole size={18} /></span>
            <div><h2>Password & security</h2><p>Keep your account protected with a strong password.</p></div>
          </div>
          <form onSubmit={submit}>
            {field('current_password', 'Current password', 'current', 'current-password', form.current_password)}
            <div className="settings-password-divider" />
            {field('new_password', 'New password', 'next', 'new-password', form.new_password)}
            {field('confirm_password', 'Confirm new password', 'confirm', 'new-password', form.confirm_password)}
            <p className="settings-password-hint">Use at least 8 characters and avoid reusing passwords from other sites.</p>
            {error && <div className="form-error" role="alert">{error}</div>}
            {notice && <div className="success-notice" role="status"><Check size={15} />{notice}</div>}
            <div className="settings-form-footer"><span><ShieldCheck size={14} /> Password changes require your current password.</span><button className="button button-primary" type="submit" disabled={saving}>{saving ? <LoaderCircle className="spin" size={15} /> : <Check size={15} />}{saving ? 'Updating…' : 'Update password'}</button></div>
          </form>
        </section>

        <div className="settings-hub-side">
          <section className="settings-hub-card settings-action-card">
            <div className="settings-hub-card-heading">
              <span className="settings-hub-icon"><UserRound size={18} /></span>
              <div><h2>Personal information</h2><p>Update your name and email address.</p></div>
            </div>
            <Link className="settings-action-link" to="/profile">Manage profile <ArrowUpRight size={15} /></Link>
          </section>

          <section className="settings-hub-card settings-action-card">
            <div className="settings-hub-card-heading">
              <span className="settings-hub-icon"><CreditCard size={18} /></span>
              <div><h2>Plan & billing</h2><p>Review your plan, payments, and subscription status.</p></div>
            </div>
            <Link className="settings-action-link" to="/billing">View billing <ArrowUpRight size={15} /></Link>
          </section>

          <section className="settings-session-card">
            <div><strong>Sign out</strong><p className="settings-session-description">End your current session on this device.</p></div>
            <button className="settings-signout-button" type="button" onClick={signOut}><LogOut size={14} /> Sign out</button>
          </section>
        </div>
      </div>
    </main>
  )
}
