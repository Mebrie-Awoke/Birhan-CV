import { useEffect, useState } from 'react'
import { Check, Crown, LoaderCircle, ShieldCheck, Sparkles, Upload, Clock3 } from 'lucide-react'
import { billingApi } from '../api/billing'
import { accountApi } from '../api/account'
import { getApiError } from '../utils/apiErrors'

const usageItems = [['resume_export', 'PDF exports'], ['resume_analysis', 'Resume analyses'], ['job_match', 'Job matches'], ['cover_letter', 'Cover letters']]

function UsageSummary({ usage, premium }) {
  if (premium) return <div className="billing-usage-unlimited"><Sparkles size={17} /> Premium is active. Your resume and AI tools have no monthly usage caps.</div>
  return <section className="billing-usage"><div className="billing-usage-heading"><div><span className="eyebrow">FREE PLAN USAGE</span><h2>Your current allowances</h2></div><span>Rolling 30-day limits</span></div><div className="billing-usage-grid">{usageItems.map(([key, label]) => { const item = usage?.[key] || { limit: key === 'resume_export' ? 1 : 2, used: 0, remaining: key === 'resume_export' ? 1 : 2 }; return <article className="billing-usage-item" key={key}><span>{label}</span><strong>{item.remaining} <small>of {item.limit} left</small></strong><div className="billing-usage-track"><i style={{ width: `${Math.min(100, (item.used / item.limit) * 100)}%` }} /></div>{item.resets_at && <small>Resets {new Date(item.resets_at).toLocaleDateString()}</small>}</article> })}</div></section>
}

export default function BillingPage() {
  const [subscription, setSubscription] = useState(null)
  const [method, setMethod] = useState('telebirr')
  const [reference, setReference] = useState('')
  const [proof, setProof] = useState(null)
  const [proofInputKey, setProofInputKey] = useState(0)
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  async function load() {
    setLoading(true); setError('')
    try { setSubscription(await billingApi.getSubscription()) }
    catch (e) { setError(getApiError(e)) }
    finally { setLoading(false) }
  }
  useEffect(() => { load() }, [])

  async function submit(event) {
    event.preventDefault(); setError(''); setNotice('')
    if (!proof) { setError('Please attach your transfer screenshot.'); return }
    const form = new FormData()
    form.append('method', method); form.append('transaction_reference', reference.trim()); form.append('proof', proof)
    setSubmitting(true)
    try {
      const result = await billingApi.submitManualPayment(form)
      setNotice(result.detail || 'Payment proof submitted for administrator review.')
      setReference(''); setProof(null)
      setProofInputKey(value => value + 1)
      await load()
    } catch (e) { setError(getApiError(e)) }
    finally { setSubmitting(false) }
  }

  const accounts = subscription?.payment_accounts || {}
  const account = accounts[method] || {}
  const pending = (subscription?.payment_requests || []).some(item => item.status === 'pending')

  return <main className="billing-page">
    <header className="page-title-row"><span className="page-icon"><Crown size={20} /></span><div><span className="eyebrow">PROSPIRA PLANS</span><h1>Plans and billing</h1><p>Upgrade your career workspace with Premium.</p></div></header>
    {error && <div className="form-error" role="alert">{error}</div>}
    {notice && <div className="success-notice" role="status"><Check size={15} /> {notice}</div>}
    {loading ? <div className="state-panel"><LoaderCircle className="spin" size={20} /> Loading your plan…</div> : <>
      <div className="billing-current-plan"><span><ShieldCheck size={17} /> Current plan</span><strong>{subscription?.premium_active ? 'Premium' : 'Free'}</strong>{subscription?.current_period_end && subscription?.premium_active && <small>Active until {new Date(subscription.current_period_end).toLocaleDateString()}</small>}</div>
      <div className="billing-plans">
        <article className="billing-plan-card"><span className="eyebrow">STARTER</span><h2>Free</h2><p className="billing-price">ETB 0 <small>/ always</small></p><ul><li><Check size={15} /> Create unlimited resumes</li><li><Check size={15} /> 1 PDF export every 30 days</li><li><Check size={15} /> 2 resume analyses every 30 days</li><li><Check size={15} /> 2 job matches every 30 days</li><li><Check size={15} /> 2 cover letters every 30 days</li><li><Check size={15} /> Edit and save your resumes</li></ul><span className="billing-plan-current">{subscription?.premium_active ? 'Available plan' : 'Your current plan'}</span></article>
        <article className="billing-plan-card billing-plan-premium"><span className="eyebrow"><Sparkles size={13} /> UNLOCK YOUR WORKFLOW</span><h2>Premium</h2><p className="billing-price">ETB 500 <small>/ 30 days</small></p><ul><li><Check size={15} /> Everything in Free</li><li><Check size={15} /> Unlimited PDF exports</li><li><Check size={15} /> Unlimited resume analyses</li><li><Check size={15} /> Unlimited job matches</li><li><Check size={15} /> Unlimited cover letters</li><li><Check size={15} /> Unlimited resume creation</li></ul>{subscription?.premium_active ? <span className="billing-plan-current">Premium is active</span> : <p className="billing-payment-intro">Pay by Telebirr or CBE transfer. Premium is activated only after an administrator confirms the payment in the receiving account.</p>}</article>
      </div>
      {!subscription?.premium_active && <section className="billing-manual-payment">
        <div className="billing-payment-heading"><div><span className="eyebrow">MANUAL PAYMENT</span><h2>Transfer ETB 500</h2><p>Use the account details below, then submit your transaction reference and screenshot.</p></div><span className="billing-payment-price">ETB 500</span></div>
        <div className="billing-method-switch"><button type="button" className={method === 'telebirr' ? 'selected' : ''} onClick={() => setMethod('telebirr')}>Telebirr</button><button type="button" className={method === 'cbe' ? 'selected' : ''} onClick={() => setMethod('cbe')}>CBE</button></div>
        <div className="billing-account-details">{account.account_number ? <><div><small>Account name</small><strong>{account.account_name || 'Not provided'}</strong></div><div><small>{method === 'telebirr' ? 'Telebirr number' : 'CBE account number'}</small><strong>{account.account_number}</strong></div>{method === 'cbe' && account.branch && <div><small>Branch</small><strong>{account.branch}</strong></div>}</> : <p>Payment account details have not been configured yet. Please check back later.</p>}</div>
        <form className="billing-proof-form" onSubmit={submit}>
          <label className="field"><span>Transaction reference / receipt number</span><input value={reference} onChange={e => setReference(e.target.value)} maxLength={120} required placeholder="Enter the transaction ID shown in your receipt" /></label>
          <label className="field"><span>Payment screenshot (JPG, PNG or WebP; max 4 MB)</span><input key={proofInputKey} type="file" accept="image/jpeg,image/png,image/webp" onChange={e => setProof(e.target.files?.[0] || null)} required /></label>
          {proof && <small className="billing-proof-selected">{proof.name} · {(proof.size / 1024 / 1024).toFixed(2)} MB</small>}
          <button className="button button-primary" type="submit" disabled={submitting || !account.account_number || pending}>{submitting ? <LoaderCircle className="spin" size={15} /> : <Upload size={15} />}{submitting ? 'Submitting proof…' : 'Submit payment for verification'}</button>
          {pending && <p className="billing-pending-note"><Clock3 size={15} /> You already have a payment awaiting review. Please wait for the administrator's decision.</p>}
        </form>
      </section>}
      <section className="billing-payment-history"><h2>Your payment requests</h2>{(subscription?.payment_requests || []).length ? <div className="billing-request-list">{subscription.payment_requests.map(item => <article key={item.id}><div><strong>{item.method_label} · ETB {item.amount}</strong><small>Reference: {item.transaction_reference} · {new Date(item.created_at).toLocaleString()}</small>{item.admin_note && <small>Admin note: {item.admin_note}</small>}</div><span className={'admin-status ' + (item.status === 'rejected' ? 'inactive' : 'active')}>{item.status}</span></article>)}</div> : <p>No payment requests submitted yet.</p>}</section>
      <UsageSummary usage={subscription?.usage} premium={subscription?.premium_active} />
      <p className="billing-renewal-note">Premium lasts 30 days after administrator approval and does not renew automatically. Keep your transaction receipt until the request is reviewed.</p>
    </>}
  </main>
}
