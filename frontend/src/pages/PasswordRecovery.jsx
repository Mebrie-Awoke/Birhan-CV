import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { LoaderCircle } from 'lucide-react'
import { authApi } from '../api/auth'
import { getApiError } from '../utils/apiErrors'

export default function PasswordRecovery({ mode }) {
  const isReset = mode === 'reset'
  const { token } = useParams()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  async function submit(event) {
    event.preventDefault()
    setError('')
    setSuccess('')
    if (isReset && password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }
    if (isReset && password.length < 8) {
      setError('Password must contain at least 8 characters.')
      return
    }
    setBusy(true)
    try {
      if (isReset) {
        const result = await authApi.completePasswordReset(token, password)
        setSuccess(result.detail || 'Your password has been updated. You can now sign in.')
      } else {
        const result = await authApi.requestPasswordReset(email.trim().toLowerCase())
        setSuccess(result.detail || 'If an account matches that email, your request has been sent for review.')
      }
    } catch (requestError) {
      setError(getApiError(requestError))
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="auth-minimal-page">
      <Link to="/" className="auth-minimal-brand" aria-label="Prospira home">
        <span className="auth-minimal-mark" aria-hidden="true"><svg viewBox="0 0 48 48" width="25" height="25" fill="none"><path d="M24 4.5 29.3 18.7 43.5 24 29.3 29.3 24 43.5 18.7 29.3 4.5 24 18.7 18.7 24 4.5Z" stroke="currentColor" strokeWidth="3" strokeLinejoin="round"/><path d="m38 5 .9 3.1 3.1.9-3.1.9L38 13l-.9-3.1L34 9l3.1-.9L38 5Z" stroke="currentColor" strokeWidth="1.7"/></svg></span>
        <span>Prospira</span>
      </Link>
      <section className="auth-minimal-card">
        <header className="auth-minimal-heading">
          <h1>{isReset ? 'Set a new password' : 'Reset your password'}</h1>
          <p>{isReset ? 'Choose a new password for your Prospira account.' : 'Submit a request and the administrator will review it before a reset link is sent.'}</p>
        </header>
        <form className="auth-minimal-form" onSubmit={submit}>
          {isReset ? <>
            <label className="auth-minimal-field"><span>New password</span><input type="password" autoComplete="new-password" minLength={8} placeholder="At least 8 characters" value={password} onChange={e => setPassword(e.target.value)} required /></label>
            <label className="auth-minimal-field"><span>Confirm new password</span><input type="password" autoComplete="new-password" minLength={8} placeholder="Re-enter your password" value={confirmPassword} onChange={e => setConfirmPassword(e.target.value)} required /></label>
          </> : <label className="auth-minimal-field"><span>Email address</span><input type="email" autoComplete="email" placeholder="The email linked to your account" value={email} onChange={e => setEmail(e.target.value)} required /></label>}
          {error && <div className="auth-minimal-error" role="alert">{error}</div>}
          {success && <div className="auth-minimal-feedback" role="status">{success}</div>}
          <button type="submit" className="auth-minimal-submit" disabled={busy || Boolean(success)}>
            {busy && <LoaderCircle className="spin" size={16} />}
            {busy ? 'Please wait…' : isReset ? 'Update password' : 'Send reset request'}
          </button>
        </form>
        <Link className="auth-minimal-back" to="/login">Back to sign in</Link>
      </section>
      <p className="auth-minimal-footer">© {new Date().getFullYear()} Prospira</p>
    </main>
  )
}
