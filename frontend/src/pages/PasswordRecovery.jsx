import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { LoaderCircle, CheckCircle2, Clock3, XCircle, AlertCircle } from 'lucide-react'
import { authApi } from '../api/auth'
import { getApiError } from '../utils/apiErrors'

const TRACKING_KEY = 'prospira_password_reset_tracking'

function readTrackingToken() {
  const token = localStorage.getItem(TRACKING_KEY) || sessionStorage.getItem(TRACKING_KEY) || ''
  if (token) localStorage.setItem(TRACKING_KEY, token)
  return token
}

export default function PasswordRecovery() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [trackingToken, setTrackingToken] = useState(readTrackingToken)
  const [status, setStatus] = useState(trackingToken ? 'pending' : 'idle')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  useEffect(() => {
    if (!trackingToken || !['pending', 'approved'].includes(status)) return undefined
    let cancelled = false
    const checkStatus = async () => {
      try {
        const result = await authApi.getPasswordResetStatus(trackingToken)
        if (cancelled) return
        setStatus(result.status || 'pending')
      } catch {
        // Keep the current status and retry automatically.
      }
    }
    checkStatus()
    const interval = window.setInterval(checkStatus, 3000)
    return () => {
      cancelled = true
      window.clearInterval(interval)
    }
  }, [trackingToken, status])

  async function submit(event) {
    event.preventDefault()
    setError('')
    setSuccess('')
    if (status === 'approved' && password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }
    if (status === 'approved' && password.length < 8) {
      setError('Password must contain at least 8 characters.')
      return
    }
    setBusy(true)
    try {
      if (status === 'approved') {
        const result = await authApi.completePasswordReset(trackingToken, password)
        setSuccess(result.detail || 'Your password has been updated. You can now sign in.')
        setStatus('completed')
        localStorage.removeItem(TRACKING_KEY)
        sessionStorage.removeItem(TRACKING_KEY)
        setTrackingToken('')
      } else {
        const result = await authApi.requestPasswordReset(email.trim().toLowerCase())
        if (result.tracking_token) {
          localStorage.setItem(TRACKING_KEY, result.tracking_token)
          sessionStorage.setItem(TRACKING_KEY, result.tracking_token)
          setTrackingToken(result.tracking_token)
          setStatus('pending')
        }
        setSuccess(result.detail || 'Your request has been submitted for review.')
      }
    } catch (requestError) {
      setError(getApiError(requestError))
    } finally {
      setBusy(false)
    }
  }

  const waiting = status === 'pending' && Boolean(trackingToken)
  const rejected = status === 'rejected'
  const expired = status === 'expired'

  return (
    <main className="auth-minimal-page">
      <Link to="/" className="auth-minimal-brand" aria-label="Prospira home">
        <span className="auth-minimal-mark" aria-hidden="true"><svg viewBox="0 0 48 48" width="25" height="25" fill="none"><path d="M24 4.5 29.3 18.7 43.5 24 29.3 29.3 24 43.5 18.7 29.3 4.5 24 18.7 18.7 24 4.5Z" stroke="currentColor" strokeWidth="3" strokeLinejoin="round"/><path d="m38 5 .9 3.1 3.1.9-3.1.9L38 13l-.9-3.1L34 9l3.1-.9L38 5Z" stroke="currentColor" strokeWidth="1.7"/></svg></span>
        <span>Prospira</span>
      </Link>
      <section className="auth-minimal-card">
        <header className="auth-minimal-heading">
          <h1>{status === 'approved' ? 'Create a new password' : status === 'completed' ? 'Password updated' : rejected ? 'Request not approved' : expired ? 'Approval expired' : 'Reset your password'}</h1>
          <p>{status === 'approved' ? 'Your request was approved. Choose a new password below.' : status === 'completed' ? 'Your password has been changed successfully.' : rejected ? 'You can submit a new request if you still need to reset your password.' : expired ? 'Your approval is no longer valid. Submit a new request to continue.' : 'Submit a request and watch this page for the administrator’s decision.'}</p>
        </header>

        {waiting && <div className="auth-minimal-feedback" role="status"><Clock3 size={17} /> Your request is waiting for administrator approval. This page checks for updates automatically.</div>}
        {status === 'approved' && <div className="auth-minimal-feedback" role="status"><CheckCircle2 size={17} /> Approved. You can now create your new password.</div>}
        {success && status !== 'completed' && <div className="auth-minimal-feedback" role="status">{success}</div>}
        {error && <div className="auth-minimal-error" role="alert">{error}</div>}

        {(rejected || expired) ? (
          <div className="password-reset-decision" role="status">
            <span className="password-reset-decision-icon"><AlertCircle size={26} strokeWidth={2} /></span>
            <p>{rejected ? 'Your password reset request was declined by the administrator.' : 'The one-hour password reset approval window has ended.'}</p>
            <button type="button" className="auth-minimal-submit password-reset-retry" onClick={() => { sessionStorage.removeItem(TRACKING_KEY); localStorage.removeItem(TRACKING_KEY); setTrackingToken(''); setStatus('idle'); setSuccess(''); setError(''); setPassword(''); setConfirmPassword('') }}>Submit a new request</button>
            <Link className="password-reset-secondary-link" to="/login">Back to sign in</Link>
          </div>
        ) : status === 'completed' ? (
          <div className="password-reset-complete" role="status">
            <span className="password-reset-success-icon"><CheckCircle2 size={27} strokeWidth={2.1} /></span>
            <Link className="auth-minimal-submit password-reset-login" to="/login">Back to sign in</Link>
            <button type="button" className="password-reset-secondary" onClick={() => { sessionStorage.removeItem(TRACKING_KEY); localStorage.removeItem(TRACKING_KEY); setTrackingToken(''); setStatus('idle'); setSuccess(''); setError(''); setPassword(''); setConfirmPassword('') }}>Submit another request</button>
          </div>
        ) : status === 'approved' ? (
          <form className="auth-minimal-form" onSubmit={submit}>
            <label className="auth-minimal-field"><span>New password</span><input type="password" autoComplete="new-password" minLength={8} placeholder="At least 8 characters" value={password} onChange={e => setPassword(e.target.value)} required /></label>
            <label className="auth-minimal-field"><span>Confirm new password</span><input type="password" autoComplete="new-password" minLength={8} placeholder="Re-enter your password" value={confirmPassword} onChange={e => setConfirmPassword(e.target.value)} required /></label>
            <button type="submit" className="auth-minimal-submit" disabled={busy}>{busy && <LoaderCircle className="spin" size={16} />}{busy ? 'Please wait…' : 'Save new password'}</button>
          </form>
        ) : !trackingToken && status !== 'completed' ? (
          <form className="auth-minimal-form" onSubmit={submit}>
            <label className="auth-minimal-field"><span>Email address</span><input type="email" autoComplete="email" placeholder="The email linked to your account" value={email} onChange={e => setEmail(e.target.value)} required /></label>
            <button type="submit" className="auth-minimal-submit" disabled={busy}>{busy && <LoaderCircle className="spin" size={16} />}{busy ? 'Please wait…' : 'Send reset request'}</button>
          </form>
        ) : null}
        {status !== 'completed' && !rejected && !expired && <Link className="auth-minimal-back" to="/login">Back to sign in</Link>}
      </section>
      <p className="auth-minimal-footer">© {new Date().getFullYear()} Prospira</p>
    </main>
  )
}
