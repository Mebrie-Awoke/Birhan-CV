import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { Eye, EyeOff, LoaderCircle } from 'lucide-react'
import { useAuth } from '../auth/AuthContext'
import { getApiError } from '../utils/apiErrors'

export default function AuthPage({ mode }) {
  const isRegistering = mode === 'register'
  const { isAuthenticated, login, register } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ username: '', email: '', password: '', confirmPassword: '' })
  const [showPassword, setShowPassword] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  if (isAuthenticated) return <Navigate to="/" replace />

  async function submit(event) {
    event.preventDefault()
    const username = form.username.trim()
    const email = form.email.trim().toLowerCase()

    if (!username) {
      setError(isRegistering ? 'Choose a username.' : 'Enter your username or email.')
      return
    }
    if (isRegistering && !email) {
      setError('Enter your email address.')
      return
    }
    if (isRegistering && form.password !== form.confirmPassword) {\n      setError('Passwords do not match.')\n      return\n    }\n    if (isRegistering && form.password.length < 8) {
      setError('Password must contain at least 8 characters.')
      return
    }

    setBusy(true)
    setError('')
    try {
      if (isRegistering) await register({ username, email, password: form.password })
      else await login({ username, password: form.password })
      navigate('/', { replace: true })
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
          <h1>{isRegistering ? 'Create your account' : 'Welcome back'}</h1>
          <p>{isRegistering ? 'Get started with Prospira.' : 'Sign in to continue to Prospira.'}</p>
        </header>

        <form onSubmit={submit} className="auth-minimal-form">
          {isRegistering && (
            <label className="auth-minimal-field">
              <span>Username</span>
              <input
                autoComplete="username"
                placeholder="Choose a username"
                value={form.username}
                onChange={event => setForm({ ...form, username: event.target.value })}
                required
              />
            </label>
          )}

          <label className="auth-minimal-field">
            <span>{isRegistering ? 'Email address' : 'Username or email'}</span>
            <input
              type={isRegistering ? 'email' : 'text'}
              autoComplete={isRegistering ? 'email' : 'username'}
              placeholder={isRegistering ? 'name@example.com' : 'Enter your username or email'}
              value={isRegistering ? form.email : form.username}
              onChange={event => setForm(isRegistering ? { ...form, email: event.target.value } : { ...form, username: event.target.value })}
              required
            />
          </label>

          <label className="auth-minimal-field">
            <span>Password</span>
            <span className="auth-minimal-password">
              <input
                type={showPassword ? 'text' : 'password'}
                autoComplete={isRegistering ? 'new-password' : 'current-password'}
                minLength={isRegistering ? 8 : undefined}
                placeholder="Enter your password"
                value={form.password}
                onChange={event => setForm({ ...form, password: event.target.value })}
                required
              />
              <button
                type="button"
                onClick={() => setShowPassword(value => !value)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? <EyeOff size={17} /> : <Eye size={17} />}
              </button>
            </span>
          </label>

          {isRegistering && (
            <label className="auth-minimal-field">
              <span>Confirm password</span>
              <span className="auth-minimal-password">
                <input
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="new-password"
                  placeholder="Re-enter your password"
                  value={form.confirmPassword}
                  onChange={event => setForm({ ...form, confirmPassword: event.target.value })}
                  required
                />
              </span>
            </label>
          )}

          {!isRegistering && (
            <div className="auth-minimal-forgot">
              <Link to="/forgot-password">Forgot password?</Link>
            </div>
          )}

          {error && <div className="auth-minimal-error" role="alert">{error}</div>}

          <button type="submit" className="auth-minimal-submit" disabled={busy}>
            {busy && <LoaderCircle className="spin" size={16} />}
            {busy ? 'Please wait…' : isRegistering ? 'Create account' : 'Sign in'}
          </button>
        </form>

        <p className="auth-minimal-switch">
          {isRegistering ? 'Already have an account?' : "Don't have an account?"}
          {' '}
          <Link to={isRegistering ? '/login' : '/register'}>
            {isRegistering ? 'Sign in' : 'Create account'}
          </Link>
        </p>
      </section>

      <p className="auth-minimal-footer">© {new Date().getFullYear()} Prospira</p>
    </main>
  )
}
