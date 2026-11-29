import { useCallback, useEffect, useState } from 'react'
import { Activity, CreditCard, FileText, RefreshCw, ShieldCheck, Users, UserCheck, Search, AlertCircle } from 'lucide-react'
import { adminApi } from '../api/admin'
import { useAuth } from '../auth/AuthContext'

const sections = [
  ['users', 'Users'], ['resumes', 'Resumes'], ['analyses', 'AI analyses'],
  ['cover-letters', 'Cover letters'], ['subscriptions', 'Subscriptions'],
  ['payments', 'Payments'], ['password-resets', 'Password resets'], ['audit-logs', 'Audit log'], ['settings', 'Platform settings'],
]

function Metric({ label, value, icon: Icon }) {
  return <article className="admin-metric"><span><Icon size={18} /></span><small>{label}</small><strong>{value ?? '—'}</strong></article>
}

export default function AdminDashboard() {
  const [overview, setOverview] = useState(null)
  const [section, setSection] = useState('users')
  const [data, setData] = useState({ results: [], count: 0 })
  const [search, setSearch] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [proofUrl, setProofUrl] = useState('')
  const [accountForm, setAccountForm] = useState({ telebirr_account_name: '', telebirr_account_number: '', cbe_account_name: '', cbe_account_number: '', cbe_branch: '' })
  const { isSuperuser } = useAuth()

  const load = useCallback(async () => {
    setBusy(true); setError('')
    try {
      const [summary, records] = await Promise.all([adminApi.overview(), adminApi.list(section)])
      setOverview(summary); setData(records)
      if (section === 'settings') setAccountForm({ telebirr_account_name: records.results[0]?.telebirr_account_name || '', telebirr_account_number: records.results[0]?.telebirr_account_number || '+251922545447', cbe_account_name: records.results[0]?.cbe_account_name || '', cbe_account_number: records.results[0]?.cbe_account_number || '1000591936666', cbe_branch: records.results[0]?.cbe_branch || '' })
    } catch (e) {
      setError(e.response?.data?.detail || 'Unable to load administrator data. Check your permissions and API connection.')
    } finally { setBusy(false) }
  }, [section])

  useEffect(() => { load() }, [load])

  async function toggleBan(user) {
    const banned = !user.is_banned
    let reason = ''
    if (banned) {
      reason = window.prompt(`Optional reason for banning ${user.username}:`) || ''
      if (!window.confirm(`Ban ${user.username}? They will be signed out and blocked from logging in until unbanned.`)) return
    } else if (!window.confirm(`Unban ${user.username} and restore login access?`)) return
    try {
      await adminApi.banUser(user.id, { banned, reason })
      setNotice(banned ? 'User banned. Existing sessions have been revoked.' : 'User unbanned.')
      await load()
    } catch (e) { setError(e.response?.data?.detail || 'Could not update this account.') }
  }

  async function deleteUserWork(user) {
    if (!window.confirm(`Permanently delete all resumes, analyses, and cover letters belonging to ${user.username}? The account and payment history will remain. This cannot be undone.`)) return
    try {
      const result = await adminApi.deleteUserWork(user.id)
      const removed = result.deleted || {}
      setNotice(`Deleted ${removed.resumes || 0} resumes, ${removed.analyses || 0} analyses, and ${removed.cover_letters || 0} cover letters.`)
      await load()
    } catch (e) { setError(e.response?.data?.detail || 'Could not delete this user’s work.') }
  }

  async function updateSetting(key, value) {
    try { await adminApi.updateSettings({ [key]: value }); await load() }
    catch (e) { setError(e.response?.data?.detail || 'Could not update platform settings.') }
  }

  async function removeRecord(item) {
    if (!window.confirm("Permanently delete this record? This cannot be undone.")) return
    try { await adminApi.deleteRecord(section, item.id); await load() }
    catch (e) { setError(e.response?.data?.detail || "Could not delete this record.") }
  }

  async function toggleSubscription(subscription) {
    const nextPlan = subscription.plan === "premium" ? "free" : "premium"
    const accountName = subscription.full_name || subscription.username || subscription.email || 'this user'
    if (!window.confirm(`Change ${accountName}'s plan to ${nextPlan === 'premium' ? 'Premium' : 'Free'}?`)) return
    try { await adminApi.updateSubscription(subscription.id, { plan: nextPlan }); setNotice(`${accountName}'s plan is now ${nextPlan}.`); await load() }
    catch (e) { setError(e.response?.data?.detail || "Could not update subscription.") }
  }

  async function viewProof(payment) {
    try { const blob = await adminApi.getPaymentProof(payment.id); if (proofUrl) URL.revokeObjectURL(proofUrl); setProofUrl(URL.createObjectURL(blob)) }
    catch (e) { setError(e.response?.data?.detail || 'Could not load payment proof.') }
  }
  async function reviewPayment(payment, decision) {
    let admin_note = ''
    if (decision === 'reject') { admin_note = window.prompt('Enter the reason for rejecting this payment:'); if (!admin_note || !admin_note.trim()) return }
    else if (!window.confirm('Confirm that you checked the receiving account and the ETB 500 transfer actually arrived. Approve this payment and activate 30-day Premium?')) return
    try { await adminApi.reviewPayment(payment.id, { decision, admin_note }); await load() }
    catch (e) { setError(e.response?.data?.detail || 'Could not review this payment.') }
  }
  async function savePaymentAccounts() {
    try { await adminApi.updateSettings(accountForm); await load() }
    catch (e) { setError(e.response?.data?.detail || 'Could not save payment account details.') }
  }

  async function reviewPasswordReset(item, decision) {
    const verb = decision === 'approve' ? 'approve the password reset request from' : 'reject the password reset request from'
    if (!window.confirm(`Are you sure you want to ${verb} ${item.email}?`)) return
    try {
      const result = await adminApi.reviewPasswordReset(item.id, { decision })
      setNotice(result.detail || 'Password reset request reviewed.')
      await load()
    } catch (e) { setError(e.response?.data?.detail || 'Could not review this password reset request.') }
  }

  async function toggleAdmin(user) {
    try {
      await adminApi.updateUser(user.id, { is_staff: !user.is_staff })
      await load()
    } catch (e) { setError(e.response?.data?.detail || 'Could not update administrator access.') }
  }

  const rows = data.results.filter(item => {
    const haystack = [item.username, item.email, item.full_name, item.title, item.tx_ref, item.transaction_reference, item.status, item.action].filter(Boolean).join(' ').toLowerCase()
    return haystack.includes(search.toLowerCase())
  })

  return <div className="admin-page">
    <header className="admin-heading">
      <div><span className="eyebrow">PLATFORM CONTROL CENTER</span><h1>Administration</h1><p>Manage platform accounts, content, subscriptions and activity.</p></div>
      <button className="button button-secondary" onClick={load} disabled={busy}><RefreshCw size={15} className={busy ? 'spin' : ''}/> Refresh</button>
    </header>
    {error && <div className="admin-error" role="alert"><AlertCircle size={17}/>{error}</div>}
    {notice && <div className="success-notice" role="status">{notice}</div>}
    <section className="admin-metrics">
      <Metric label="Total users" value={overview?.users} icon={Users}/>
      <Metric label="Active users" value={overview?.active_users} icon={UserCheck}/>
      <Metric label="Resumes" value={overview?.resumes} icon={FileText}/>
      <Metric label="AI analyses" value={overview?.analyses} icon={Activity}/>
      <Metric label="Premium plans" value={overview?.premium_subscriptions} icon={CreditCard}/>
      <Metric label="Successful payments" value={overview?.successful_payments} icon={ShieldCheck}/>
    </section>
    <section className="admin-panel">
      <div className="admin-panel-head"><div><h2>Platform records</h2><p>{data.count ?? 0} records in this section</p></div><label className="admin-search"><Search size={16}/><input value={search} onChange={e => setSearch(e.target.value)} placeholder="Search records"/></label></div>
      <nav className="admin-tabs" aria-label="Administration sections">
        {sections.map(([key, label]) => <button key={key} className={section === key ? 'selected' : ''} onClick={() => { setSection(key); setSearch('') }}>{label}</button>)}
      </nav>
      {section === 'settings' ? <div className="admin-settings">{[['registration_enabled','New registrations','Allow visitors to create accounts.'],['ai_enabled','AI features','Allow resume analysis and cover-letter generation.']].map(([key,label,help]) => <div className="admin-setting" key={key}><div><strong>{label}</strong><small>{help}</small></div><button className={(data.results[0]?.[key] ?? true) ? 'enabled' : ''} onClick={() => updateSetting(key, !(data.results[0]?.[key] ?? true))}>{(data.results[0]?.[key] ?? true) ? 'Enabled' : 'Disabled'}</button></div>)}<div className="admin-payment-accounts"><h3>Premium receiving accounts</h3><p>These details appear on the customer Billing page.</p><div className="admin-payment-fields">{[['telebirr_account_name','Telebirr account name'],['telebirr_account_number','Telebirr number'],['cbe_account_name','CBE account name'],['cbe_account_number','CBE account number'],['cbe_branch','CBE branch (optional)']].map(([key,label]) => <label key={key}>{label}<input value={accountForm[key]} onChange={e => setAccountForm(v => ({...v,[key]:e.target.value}))} /></label>)}</div><button className="button button-primary" onClick={savePaymentAccounts}>Save payment accounts</button></div></div> : busy ? <div className="admin-empty">Loading records…</div> : rows.length === 0 ? <div className="admin-empty"><Activity size={22}/><strong>No records found</strong><span>There are no matching records in this section.</span></div> :
        <div className="admin-table-wrap"><table className="admin-table"><thead><tr><th>{section === 'subscriptions' ? 'User' : 'Record'}</th><th>Details</th><th>Status</th>{(section === 'users' || section === 'subscriptions' || section === 'payments' || section === 'password-resets' || ['resumes','analyses','cover-letters'].includes(section)) && <th>Actions</th>}</tr></thead><tbody>
          {rows.map(item => <tr key={item.id || item.tx_ref}>
            <td><strong>{section === 'subscriptions' ? (item.full_name || item.username || item.email || 'Unknown user') : (item.username || item.full_name || item.title || item.tx_ref || item.action || item.id)}</strong><small>{section === 'subscriptions' ? (item.email || item.username || 'Account details unavailable') : (item.email || item.target_type || item.plan || item.currency || '')}</small></td>
            <td>{section === 'password-resets' ? <div><small>{item.created_at ? new Date(item.created_at).toLocaleString() : ''}</small><small>Awaiting administrator review</small></div> : section === 'payments' ? <div><strong>{item.method} · ETB {item.amount}</strong><small>Reference: {item.transaction_reference}</small><small>{item.email}</small><small>{item.created_at ? new Date(item.created_at).toLocaleString() : ''}</small></div> : item.created_at ? new Date(item.created_at).toLocaleString() : item.updated_at ? new Date(item.updated_at).toLocaleString() : item.overall_score != null ? `Score: ${item.overall_score}` : item.amount ? `${item.amount} ${item.currency || ''}` : '—'}</td>
            <td><span className={`admin-status ${item.is_banned || item.is_active === false || item.status === 'failed' ? 'inactive' : 'active'}`}>{item.is_banned ? 'Banned' : item.is_active === false ? 'Disabled' : item.status || (section === 'subscriptions' ? (item.is_staff ? 'Administrator · ' : '') + (item.plan || 'free') : item.is_staff ? 'Administrator' : item.plan || 'Active')}</span></td>
            {section === 'users' && <td><div className="admin-actions"><button onClick={() => toggleBan(item)}>{item.is_banned ? 'Unban' : 'Ban user'}</button><button onClick={() => deleteUserWork(item)}>Delete user work</button>{isSuperuser && <button onClick={() => toggleAdmin(item)}>{item.is_staff ? 'Remove admin' : 'Make admin'}</button>}</div></td>}{section === 'subscriptions' && <td><div className="admin-actions"><button onClick={() => toggleSubscription(item)}>{item.plan === 'premium' ? 'Set free' : 'Grant premium'}</button></div></td>}{section === 'password-resets' && <td><div className="admin-actions"><button onClick={() => reviewPasswordReset(item, 'approve')}>Approve</button><button onClick={() => reviewPasswordReset(item, 'reject')}>Reject</button></div></td>}{section === 'payments' && <td><div className="admin-actions">{item.proof_available && <button onClick={() => viewProof(item)}>View screenshot</button>}{item.method && item.status === 'pending' && <><button onClick={() => reviewPayment(item, 'approve')}>Approve</button><button onClick={() => reviewPayment(item, 'reject')}>Reject</button></>}</div></td>}{['resumes','analyses','cover-letters'].includes(section) && <td><div className="admin-actions"><button onClick={() => removeRecord(item)}>Delete</button></div></td>}
          </tr>)}
        </tbody></table></div>}
    </section>
    {proofUrl && <div className="admin-proof-overlay" onClick={() => setProofUrl("")}><div className="admin-proof-dialog" onClick={e => e.stopPropagation()}><button onClick={() => setProofUrl("")}>Close</button><img src={proofUrl} alt="Customer payment proof" /></div></div>}
    <p className="admin-footnote"><ShieldCheck size={14}/> Administrative actions are permission-checked and recorded in the audit log. Superuser elevation is restricted to the server-side bootstrap command.</p>
  </div>
}
