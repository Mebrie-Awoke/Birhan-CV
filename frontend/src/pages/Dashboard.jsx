import { useEffect, useState } from 'react'
import { ArrowRight, CheckCircle2, FileText, Plus, ScanSearch, Sparkles, Target, Crown, Gauge } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { billingApi } from '../api/billing'
import ResumeCollection from '../components/resumes/ResumeCollection'
const quotaLabels = [['resume_export', 'PDF exports'], ['resume_analysis', 'Resume analyses'], ['job_match', 'Job matches'], ['cover_letter', 'Cover letters']]
export default function Dashboard() {
  const { username, fullName } = useAuth()
  const displayName = fullName?.trim() || username?.trim() || 'there'
  const [subscription, setSubscription] = useState(null)
  useEffect(() => {
    let active = true
    billingApi.getSubscription().then(data => { if (active) setSubscription(data) }).catch(() => {})
    return () => { active = false }
  }, [])
  return <div className="dashboard-page">
    <header className="dashboard-welcome"><div><span className="eyebrow">YOUR CAREER WORKSPACE</span><h1>Welcome back, <span>{displayName}</span></h1><p>Your career materials, AI tools, and applications—organized in one place.</p></div><Link to="/templates" className="button button-primary"><Plus size={17} /> Create resume <ArrowRight size={15} /></Link></header>
    <section className="dashboard-hero"><div className="dashboard-hero-copy"><span className="dashboard-hero-kicker"><Sparkles size={14} /> YOUR NEXT STEP STARTS HERE</span><h2>Turn your experience into your next opportunity.</h2><p>Create a polished resume, get focused feedback, and prepare for the roles you want.</p><div className="dashboard-hero-actions"><Link to="/templates" className="button button-primary">Build a resume <ArrowRight size={15} /></Link><Link to="/resumes" className="dashboard-text-link">View my resumes</Link></div><div className="dashboard-trust-line"><CheckCircle2 size={14} /> Your workspace is private and personal</div></div>
      <div className="dashboard-resume-art" aria-hidden="true"><div className="dashboard-art-glow" /><div className="dashboard-art-sheet"><div className="dashboard-art-top"><span /><span /><span /></div><div className="dashboard-art-profile"><i /><div><b /><small /></div></div><div className="dashboard-art-line dashboard-art-line-wide" /><div className="dashboard-art-line" /><div className="dashboard-art-section"><b /><span /><span /><span /></div><div className="dashboard-art-section dashboard-art-section-short"><b /><span /><span /></div><div className="dashboard-art-badge"><FileText size={15} /> RESUME</div></div><span className="dashboard-art-spark dashboard-art-spark-one"><Sparkles size={19} /></span><span className="dashboard-art-spark dashboard-art-spark-two"><CheckCircle2 size={17} /></span></div>
    </section>
    <section className="dashboard-tools" aria-label="Career tools">
      <Link to="/analyzer" className="dashboard-tool-card"><span className="dashboard-tool-icon"><ScanSearch size={19} /></span><span><strong>Resume analyzer</strong><small>Get actionable feedback</small></span><ArrowRight size={16} /></Link>
      <Link to="/job-match" className="dashboard-tool-card"><span className="dashboard-tool-icon dashboard-tool-icon-violet"><Target size={19} /></span><span><strong>Job match</strong><small>Compare your resume to a role</small></span><ArrowRight size={16} /></Link>
      <Link to="/cover-letter" className="dashboard-tool-card"><span className="dashboard-tool-icon dashboard-tool-icon-amber"><FileText size={19} /></span><span><strong>Cover letter</strong><small>Prepare a tailored application</small></span><ArrowRight size={16} /></Link>
    </section>
    {subscription && <section className="dashboard-usage"><div className="dashboard-usage-heading"><span className="dashboard-usage-icon"><Gauge size={17} /></span><div><strong>{subscription.premium_active ? 'Premium workspace' : 'Your free plan usage'}</strong><small>{subscription.premium_active ? 'Your career tools are unlimited while Premium is active.' : 'Free allowances refresh every 30 days.'}</small></div><Link to="/billing">{subscription.premium_active ? 'Manage plan' : 'Upgrade'} <ArrowRight size={14} /></Link></div>
      {subscription.premium_active ? <div className="dashboard-unlimited"><Crown size={15} /> Unlimited AI tools and PDF exports</div> : <div className="dashboard-quota-grid">{quotaLabels.map(([key, label]) => { const quota = subscription.usage?.[key]; if (!quota) return null; return <div className="dashboard-quota" key={key}><span>{label}</span><strong>{quota.remaining} <small>of {quota.limit} left</small></strong><div className="dashboard-quota-track"><i style={{ width: `${quota.limit ? Math.max(0, Math.min(100, quota.remaining / quota.limit * 100)) : 100}%` }} /></div></div> })}</div>}
    </section>}
    <ResumeCollection dashboard />
  </div>
}
