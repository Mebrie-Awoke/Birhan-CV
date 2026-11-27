import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { ArrowRight, Eye, EyeOff, LoaderCircle, LockKeyhole, Mail, Sparkles, UserRound, CheckCircle2 } from 'lucide-react'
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
    <main className="auth-split-screen">
      <section className="auth-visual-panel" aria-label="Prospira introduction">
        <div className="auth-visual-glow auth-visual-glow-one" />
        <div className="auth-visual-glow auth-visual-glow-two" />
        <div className="auth-visual-grid" />
        <Link to="/" className="auth-brand auth-split-brand">
          <span className="brand-mark"><Sparkles size={19} /></span>
          <span><strong>Prospira</strong><small>Build. Apply. Grow.</small></span>
        </Link>

        <div className="auth-visual-copy">
          <span className="auth-visual-kicker">YOUR CAREER, IN MOTION</span>
          <h2>Make your next move<br /><span>your best one.</span></h2>
          <p>Build a stronger resume, discover better opportunities, and move forward with confidence.</p>
          <div className="auth-visual-points">
            <span><CheckCircle2 size={16} /> Create a standout resume</span>
            <span><CheckCircle2 size={16} /> Get practical AI-powered feedback</span>
            <span><CheckCircle2 size={16} /> Prepare for your next opportunity</span>
          </div>
        </div>

        <div className="auth-artwork" aria-hidden="true">
          <div className="auth-art-orbit auth-art-orbit-one" />
          <div className="auth-art-orbit auth-art-orbit-two" />
          <div className="auth-art-panel">
            <div className="auth-art-panel-top"><span /><span /><span /><i>PROFESSIONAL PROFILE</i></div>
            <div className="auth-art-profile">
              <div className="auth-art-avatar">P</div>
              <div><b>Career profile</b><small>Ready for your next step</small></div>
              <span className="auth-art-status">READY</span>
            </div>
            <div className="auth-art-line auth-art-line-wide" />
            <div className="auth-art-line auth-art-line-medium" />
            <div className="auth-art-section-label">EXPERIENCE</div>
            <div className="auth-art-entry"><span /><div><b /><small /></div></div>
            <div className="auth-art-entry"><span /><div><b /><small /></div></div>
            <div className="auth-art-progress"><span /><i /></div>
          </div>
          <div className="auth-art-floating auth-art-floating-top"><Sparkles size={15} /><span>Resume insights</span><b>+32%</b></div>
          <div className="auth-art-floating auth-art-floating-bottom"><CheckCircle2 size={17} /><span>Profile strength</span><b>Excellent</b></div>
        </div>
        <div className="auth-visual-footer"><span>© {new Date().getFullYear()} Prospira</span><span>Build. Apply. Grow.</span></div>
      </section>

      <section className="auth-form-panel">
        <div className="auth-form-panel-top">
          <span>{isRegistering ? 'ALREADY HAVE AN ACCOUNT?' : 'NEW TO PROSPIRA?'}</span>
          <Link to={isRegistering ? '/login' : '/register'}>{isRegistering ? 'Sign in' : 'Create account'} <ArrowRight size={14} /></Link>
        </div>

        <div className="auth-card-modern auth-split-card">
          <div className="auth-card-heading">
            <span className="eyebrow">{isRegistering ? 'GET STARTED' : 'WELCOME BACK'}</span>
            <h1>{isRegistering ? 'Create your account' : 'Sign in to Prospira'}</h1>
            <p>{isRegistering ? 'Set up your account and take the next step in your career.' : 'Sign in to continue building your next opportunity.'}</p>
          </div>

          <form onSubmit={submit} className="auth-form auth-form-modern">
            {isRegistering && (
              <label className="field">
                <span>Username</span>
                <span className="input-icon"><UserRound size={16} /><input autoComplete="username" placeholder="Choose a username" value={form.username} onChange={event => setForm({ ...form, username: event.target.value })} required /></span>
              </label>
            )}
            <label className="field">
              <span>{isRegistering ? 'Email address' : 'Username or email'}</span>
              <span className="input-icon"><Mail size={16} /><input type={isRegistering ? 'email' : 'text'} autoComplete={isRegistering ? 'email' : 'username'} placeholder={isRegistering ? 'you@example.com' : 'Enter your username or email'} value={isRegistering ? form.email : form.username} onChange={event => setForm(isRegistering ? { ...form, email: event.target.value } : { ...form, username: event.target.value })} required /></span>
            </label>
            <label className="field">
              <span>Password</span>
              <span className="input-icon"><LockKeyhole size={16} /><input type={showPassword ? 'text' : 'password'} autoComplete={isRegistering ? 'new-password' : 'current-password'} minLength={isRegistering ? 8 : undefined} placeholder="Enter your password" value={form.password} onChange={event => setForm({ ...form, password: event.target.value })} required /><button type="button" className="reveal-password" aria-label={showPassword ? 'Hide password' : 'Show password'} onClick={() => setShowPassword(value => !value)}>{showPassword ? <EyeOff size={16} /> : <Eye size={16} />}</button></span>
            </label>
            {error && <div className="form-error" role="alert">{error}</div>}
            <button type="submit" className="button button-primary auth-submit" disabled={busy}>{busy ? <LoaderCircle className="spin" size={17} /> : <ArrowRight size={17} />}{busy ? 'Please wait…' : isRegistering ? 'Create account' : 'Sign in'}</button>
          </form>

          <p className="auth-switch">{isRegistering ? 'Already have an account?' : 'New to Prospira?'} <Link to={isRegistering ? '/login' : '/register'}>{isRegistering ? 'Sign in' : 'Create an account'}</Link></p>
          <p className="auth-terms">By continuing, you agree to use Prospira responsibly and keep your account secure.</p>
        </div>
        <footer className="auth-form-footer">A clearer path to your next opportunity.</footer>
      </section>
    </main>
  )
}
