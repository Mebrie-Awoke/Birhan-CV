import { ArrowRight, CheckCircle2, FileText, Plus, ScanSearch, Sparkles, Target } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import ResumeCollection from '../components/resumes/ResumeCollection'

export default function Dashboard() {
  const { username } = useAuth()
  const displayName = username?.trim() || 'there'

  return (
    <div className="dashboard-page">
      <header className="dashboard-welcome">
        <div>
          <span className="eyebrow">PERSONAL CAREER WORKSPACE</span>
          <h1>Welcome back, <span>{displayName}</span></h1>
          <p>Your next opportunity starts with a clear story. Keep your career materials ready and up to date.</p>
        </div>
        <Link to="/templates" className="button button-primary"><Plus size={17} /> Create resume <ArrowRight size={15} /></Link>
      </header>

      <section className="dashboard-hero">
        <div className="dashboard-hero-copy">
          <span className="dashboard-hero-kicker"><Sparkles size={14} /> YOUR NEXT STEP STARTS HERE</span>
          <h2>Turn your experience into your next opportunity.</h2>
          <p>Create a polished resume, get focused feedback, and prepare for the roles you want.</p>
          <div className="dashboard-hero-actions">
            <Link to="/templates" className="button button-primary">Build a resume <ArrowRight size={15} /></Link>
            <Link to="/resumes" className="dashboard-text-link">View my resumes</Link>
          </div>
          <div className="dashboard-trust-line"><CheckCircle2 size={14} /> Your workspace is private and personal</div>
        </div>
        <div className="dashboard-resume-art" aria-hidden="true">
          <div className="dashboard-art-glow" />
          <div className="dashboard-art-sheet">
            <div className="dashboard-art-top"><span /><span /><span /></div>
            <div className="dashboard-art-profile"><i /><div><b /><small /></div></div>
            <div className="dashboard-art-line dashboard-art-line-wide" />
            <div className="dashboard-art-line" />
            <div className="dashboard-art-section"><b /><span /><span /><span /></div>
            <div className="dashboard-art-section dashboard-art-section-short"><b /><span /><span /></div>
            <div className="dashboard-art-badge"><FileText size={15} /> RESUME</div>
          </div>
          <span className="dashboard-art-spark dashboard-art-spark-one"><Sparkles size={19} /></span>
          <span className="dashboard-art-spark dashboard-art-spark-two"><CheckCircle2 size={17} /></span>
        </div>
      </section>

      <section className="dashboard-tools" aria-label="Career tools">
        <Link to="/analyzer" className="dashboard-tool-card"><span className="dashboard-tool-icon"><ScanSearch size={19} /></span><span><strong>Resume analyzer</strong><small>Get actionable feedback</small></span><ArrowRight size={16} /></Link>
        <Link to="/job-match" className="dashboard-tool-card"><span className="dashboard-tool-icon dashboard-tool-icon-violet"><Target size={19} /></span><span><strong>Job match</strong><small>Compare your resume to a role</small></span><ArrowRight size={16} /></Link>
        <Link to="/cover-letter" className="dashboard-tool-card"><span className="dashboard-tool-icon dashboard-tool-icon-amber"><FileText size={19} /></span><span><strong>Cover letter</strong><small>Prepare a tailored application</small></span><ArrowRight size={16} /></Link>
      </section>

      <ResumeCollection dashboard />
    </div>
  )
}
