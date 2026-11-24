import { useEffect, useRef, useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { FileText, House, Menu, UserRound, X, LogOut, ChevronDown, Sparkles, ScanSearch, Mail, Target, CreditCard, ShieldCheck, LayoutGrid, Settings } from 'lucide-react'
import { useAuth } from '../../auth/AuthContext'
const navigation = [
  { label: 'Overview', to: '/', icon: House, end: true },
  { label: 'My resumes', to: '/resumes', icon: FileText },
  { label: 'Templates', to: '/templates', icon: LayoutGrid },
  { label: 'Resume analyzer', to: '/analyzer', icon: ScanSearch },
  { label: 'Job match', to: '/job-match', icon: Target },
  { label: 'Cover letters', to: '/cover-letter', icon: Mail },
  { label: 'Plans', to: '/billing', icon: CreditCard },
]
export default function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false)
  const [menuOpen, setMenuOpen] = useState(false)
  const accountRef = useRef(null)
  const { username, fullName, logout, isStaff } = useAuth()
  const navigate = useNavigate()
  const displayName = fullName || username || 'Account'
  const initials = displayName.split(/\s+/).filter(Boolean).slice(0, 2).map(part => part[0]).join('').toUpperCase() || 'PR'
  function signOut() { setMenuOpen(false); logout(); navigate('/login') }
  useEffect(() => {
    function closeMenu(event) {
      if (accountRef.current && !accountRef.current.contains(event.target)) setMenuOpen(false)
      if (event.key === 'Escape') setMenuOpen(false)
    }
    document.addEventListener('pointerdown', closeMenu)
    document.addEventListener('keydown', closeMenu)
    return () => { document.removeEventListener('pointerdown', closeMenu); document.removeEventListener('keydown', closeMenu) }
  }, [])
  return <div className="app-frame">
    {mobileOpen && <button className="mobile-backdrop" aria-label="Close navigation" onClick={() => setMobileOpen(false)} />}
    <aside className={`sidebar ${mobileOpen ? 'sidebar-open' : ''}`}>
      <NavLink to="/" className="brand-lockup" onClick={() => setMobileOpen(false)}>
        <span className="brand-mark"><Sparkles size={21} strokeWidth={2.5} /></span>
        <span><strong>Prospira</strong><small>Your career workspace</small></span>
        <button className="mobile-close icon-button" aria-label="Close navigation" onClick={event => { event.preventDefault(); setMobileOpen(false) }}><X size={18} /></button>
      </NavLink>
      <div className="sidebar-section-label">WORKSPACE</div>
      <nav className="side-nav" aria-label="Main navigation">
        {navigation.map(({ label, to, icon: Icon, end }) => <NavLink key={to} to={to} end={end} className={({ isActive }) => `side-link ${isActive ? 'active' : ''}`} onClick={() => setMobileOpen(false)}><Icon size={18} strokeWidth={2} /><span>{label}</span></NavLink>)}
        {isStaff && <><div className="sidebar-section-label sidebar-admin-label">MANAGEMENT</div><NavLink to="/admin" className={({ isActive }) => `side-link ${isActive ? 'active' : ''}`} onClick={() => setMobileOpen(false)}><ShieldCheck size={18} /><span>Administration</span></NavLink></>}
      </nav>
      <div className="sidebar-spacer" />
      <section className="sidebar-promo"><div className="promo-art"><span className="promo-orbit" /><FileText size={45} strokeWidth={1.5} /><Sparkles className="promo-spark" size={18} /></div><h2>Make your next move count</h2><p>Build a clear, confident application.</p><NavLink to="/templates" className="promo-link" onClick={() => setMobileOpen(false)}>Create a resume <span>→</span></NavLink></section>
      <div className="sidebar-foot">PROSPIRA WORKSPACE <span>•</span> 2026</div>
    </aside>
    <main className="main-column">
      <header className="topbar">
        <button className="mobile-menu icon-button" aria-label="Open navigation" onClick={() => setMobileOpen(true)}><Menu size={20} /></button>
        <div className="topbar-context"><span className="context-mark"><FileText size={15} /></span><span>Career workspace</span></div>
        <div className="account-wrap" ref={accountRef}>
          <button className="account-button" onClick={() => setMenuOpen(open => !open)} aria-expanded={menuOpen}><span className="avatar">{initials}</span><span className="account-name">{displayName}</span><ChevronDown size={15} /></button>
          {menuOpen && <div className="account-menu" role="menu"><NavLink role="menuitem" to="/profile" onClick={() => setMenuOpen(false)}><UserRound size={16} /><span>Profile</span></NavLink><NavLink role="menuitem" to="/settings" onClick={() => setMenuOpen(false)}><Settings size={16} /><span>Settings</span></NavLink><button type="button" role="menuitem" onClick={signOut}><LogOut size={16} /><span>Sign out</span></button></div>}
        </div>
      </header>
      <div className="page-content"><Outlet /></div>
    </main>
  </div>
}
