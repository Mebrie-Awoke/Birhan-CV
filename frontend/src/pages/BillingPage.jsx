import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { Check, Crown, LoaderCircle, ShieldCheck, Sparkles } from 'lucide-react'
import { billingApi } from '../api/billing'
import { accountApi } from '../api/account'
import { getApiError } from '../utils/apiErrors'

const usageItems = [
  ['resume_export', 'PDF exports'],
  ['resume_analysis', 'Resume analyses'],
  ['job_match', 'Job matches'],
  ['cover_letter', 'Cover letters'],
]

function UsageSummary({ usage, premium }) {
  if (premium) return <div className="billing-usage-unlimited"><Sparkles size={17} /> Premium is active. Your resume and AI tools have no monthly usage caps.</div>
  return (
    <section className="billing-usage">
      <div className="billing-usage-heading"><div><span className="eyebrow">FREE PLAN USAGE</span><h2>Your current allowances</h2></div><span>Rolling 30-day limits</span></div>
      <div className="billing-usage-grid">
        {usageItems.map(([key, label]) => {
          const item = usage?.[key] || { limit: key === 'resume_export' ? 1 : 2, used: 0, remaining: key === 'resume_export' ? 1 : 2 }
          return <article className="billing-usage-item" key={key}>
            <span>{label}</span>
            <strong>{item.remaining} <small>of {item.limit} left</small></strong>
            <div className="billing-usage-track"><i style={{ width: `${Math.min(100, (item.used / item.limit) * 100)}%` }} /></div>
            {item.resets_at && <small>Resets {new Date(item.resets_at).toLocaleDateString()}</small>}
          </article>
        })}
      </div>
    </section>
  )
}

export default function BillingPage() {
  const [params] = useSearchParams()
  const [subscription, setSubscription] = useState(null)
  const [customer, setCustomer] = useState({ first_name: '', last_name: '', email: '' })
  const [loading, setLoading] = useState(true)
  const [checkoutLoading, setCheckoutLoading] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  async function load() {
    setLoading(true)
    try {
      const [plan, profile] = await Promise.all([billingApi.getSubscription(), accountApi.getProfile()])
      setSubscription(plan)
      setCustomer({ first_name: profile.first_name || '', last_name: profile.last_name || '', email: profile.email || '' })
    } catch (requestError) {
      setError(getApiError(requestError))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  useEffect(() => {
    const payment = params.get('payment')
    if (payment === 'success') setNotice('Payment verified. Your Premium subscription is active.')
    if (payment === 'failed') setError('The payment could not be verified. No Premium access was granted.')
    if (payment === 'pending') setNotice('Payment verification is still pending. Refresh this page in a moment.')
  }, [params])

  async function checkout(event) {
    event.preventDefault()
    setCheckoutLoading(true)
    setError('')
    setNotice('')
    try {
      const result = await billingApi.startCheckout(customer)
      window.location.assign(result.checkout_url)
    } catch (requestError) {
      setError(getApiError(requestError))
      setCheckoutLoading(false)
    }
  }

  return (
    <main className="billing-page">
      <header className="page-title-row"><span className="page-icon"><Crown size={20} /></span><div><span className="eyebrow">PROSPIRA PLANS</span><h1>Plans and billing</h1><p>Choose the plan that supports your career goals.</p></div></header>
      {error && <div className="form-error" role="alert">{error}</div>}
      {notice && <div className="success-notice" role="status"><Check size={15} /> {notice}</div>}
      {loading ? <div className="state-panel"><LoaderCircle className="spin" size={20} /> Loading your plan…</div> : <>
        <div className="billing-current-plan"><span><ShieldCheck size={17} /> Current plan</span><strong>{subscription?.premium_active ? 'Premium' : 'Free'}</strong>{subscription?.current_period_end && subscription?.premium_active && <small>Active until {new Date(subscription.current_period_end).toLocaleDateString()}</small>}</div>
        <div className="billing-plans">
          <article className="billing-plan-card">
            <span className="eyebrow">STARTER</span><h2>Free</h2><p className="billing-price">ETB 0 <small>/ always</small></p>
            <ul>
              <li><Check size={15} /> Create unlimited resumes</li>
              <li><Check size={15} /> 1 PDF export every 30 days</li>
              <li><Check size={15} /> 2 resume analyses every 30 days</li>
              <li><Check size={15} /> 2 job matches every 30 days</li>
              <li><Check size={15} /> 2 cover letters every 30 days</li>
              <li><Check size={15} /> Edit and save your resumes</li>
            </ul>
            <span className="billing-plan-current">{subscription?.premium_active ? 'Available plan' : 'Your current plan'}</span>
          </article>
          <article className="billing-plan-card billing-plan-premium">
            <span className="eyebrow"><Sparkles size={13} /> UNLOCK YOUR WORKFLOW</span><h2>Premium</h2><p className="billing-price">ETB 500 <small>/ 30 days</small></p>
            <ul>
              <li><Check size={15} /> Everything in Free</li>
              <li><Check size={15} /> Unlimited PDF exports</li>
              <li><Check size={15} /> Unlimited resume analyses</li>
              <li><Check size={15} /> Unlimited job matches</li>
              <li><Check size={15} /> Unlimited cover letters</li>
              <li><Check size={15} /> Unlimited resume creation</li>
            </ul>
            {subscription?.premium_active ? <span className="billing-plan-current">Premium is active</span> : subscription?.checkout_available ? <form onSubmit={checkout} className="billing-checkout-form">
              <label className="field"><span>First name</span><input value={customer.first_name} onChange={(event) => setCustomer((current) => ({ ...current, first_name: event.target.value }))} required /></label>
              <label className="field"><span>Last name</span><input value={customer.last_name} onChange={(event) => setCustomer((current) => ({ ...current, last_name: event.target.value }))} required /></label>
              <label className="field"><span>Email for receipt</span><input type="email" value={customer.email} onChange={(event) => setCustomer((current) => ({ ...current, email: event.target.value }))} required /></label>
              <button className="button button-primary" type="submit" disabled={checkoutLoading}>{checkoutLoading ? <LoaderCircle className="spin" size={15} /> : <Crown size={15} />} {checkoutLoading ? 'Preparing secure checkout…' : 'Upgrade for ETB 500'}</button>
            </form> : <p className="billing-unavailable">Premium subscriptions are temporarily unavailable. Please check back soon.</p>}
          </article>
        </div>
        <UsageSummary usage={subscription?.usage} premium={subscription?.premium_active} />
        <p className="billing-renewal-note">Premium is valid for 30 days from verified payment and does not renew automatically. Free allowances reset 30 days after each feature is first used.</p>
      </>}
    </main>
  )
}
