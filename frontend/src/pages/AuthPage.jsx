import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { ArrowRight, Eye, EyeOff, LoaderCircle, LockKeyhole, Mail, Sparkles, UserRound } from 'lucide-react'
import { useAuth } from '../auth/AuthContext'
import { getApiError } from '../utils/apiErrors'

export default function AuthPage({ mode }) {
  const isRegistering = mode === 'register'
  const { isAuthenticated, login, register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ username: '', email: '', password: '' })
  const [showPassword, setShowPassword] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (isAuthenticated) return <Navigate to="/" replace />

  async function submit(event) {
    event.preventDefault()
    const username = form.username.trim()
    const email = form.email.trim().toLowerCase()
    if (!username) { setError('Enter your username or email address.'); return }
    if (isRegistering && !email) { setError('Enter your email address.'); return }
    if (isRegistering && form.password.length < 8) { setError('Your password must contain at least 8 characters.'); return }
    setBusy(true); setError('')
    try {
      if (isRegistering) await register({ username, email, password: form.password })
      else await login({ username, password: form.password })
      navigate('/', { replace: true })
    } catch (requestError) { setError(getApiError(requestError)) }
    finally { setBusy(false) }
  }

  return (
    <main className="auth-screen auth-screen-modern">
      <div className="auth-modern-top">
        <Link to="/" className="auth-brand"><span className="brand-mark"><Sparkles size={19} /></span><span><strong>Prospira</strong><small>Build. Apply. Grow.</small></span></Link>
        <span className="auth-top-note">Your next opportunity starts here</span>
      </div>
      <section className="auth-card-modern">
        <div className="auth-card-heading">
          <span className="eyebrow">{isRegistering ? 'GET STARTED' : 'WELCOME BACK'}</span>
          <h1>{isRegistering ? 'Create your account' : 'Sign in to Prospira'}</h1>
          <p>{isRegistering ? 'Create your workspace and take the next step in your career.' : 'Pick up where you left off and keep moving forward.'}</p>
        </div>
        <form onSubmit={submit} className="auth-form auth-form-modern">
          {isRegistering && <label className="field"><span>Username</span><span className="input-icon"><UserRound size={16} /><input autoComplete="username" placeholder="Choose a username" value={form.username} onChange={event => setForm({ ...form, username: event.target.value })} required /></span></label>}
          <label className="field"><span>{isRegistering ? 'Email address' : 'Username or email'}</span><span className="input-icon"><Mail size={16} /><input type={isRegistering ? 'email' : 'text'} autoComplete={isRegistering ? 'email' : 'username'} placeholder={isRegistering ? 'you@example.com' : 'Enter your username or email'} value={isRegistering ? form.email : form.username} onChange={event => setForm(isRegistering ? { ...form, email: event.target.value } : { ...form, username: event.target.value })} required /></span></label>
          <label className="field"><span>Password</span><span className="input-icon"><LockKeyhole size={16} /><input type={showPassword ? 'text' : 'password'} autoComplete={isRegistering ? 'new-password' : 'current-password'} minLength={isRegistering ? 8 : undefined} placeholder="Enter your password" value={form.password} onChange={event => setForm({ ...form, password: event.target.value })} required /><button type="button" className="reveal-password" aria-label={showPassword ? 'Hide password' : 'Show password'} onClick={() => setShowPassword(value => !value)}>{showPassword ? <EyeOff size={16} /> : <Eye size={16} />}</button></span></label>
          {error && <div className="form-error" role="alert">{error}</div>}
          <button type="submit" className="button button-primary auth-submit" disabled={busy}>{busy ? <LoaderCircle className="spin" size={17} /> : <ArrowRight size={17} />}{busy ? 'Please wait…' : isRegistering ? 'Create account' : 'Sign in'}</button>
        </form>
        <p className="auth-switch">{isRegistering ? 'Already have an account?' : 'New to Prospira?'} <Link to={isRegistering ? '/login' : '/register'}>{isRegistering ? 'Sign in' : 'Create an account'}</Link></p>
        <p className="auth-terms">By continuing, you agree to use Prospira responsibly and keep your account secure.</p>
      </section>
      <footer className="auth-modern-footer">© {new Date().getFullYear()} Prospira</footer>
    </main>
  )
}
