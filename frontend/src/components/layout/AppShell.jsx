import { useEffect, useRef, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { FileText, House, Menu, UserRound, X, LogOut, ChevronDown, ScanSearch, Mail, Target, CreditCard, ShieldCheck, LayoutGrid, Settings } from 'lucide-react'
import { useAuth } from '../../auth/AuthContext'
const navigation = [
  { label: 'Overview', to: '/', icon: House, end: true },
  { label: 'Resumes', to: '/resumes', icon: FileText },
  { label: 'Templates', to: '/templates', icon: LayoutGrid },
  { label: 'Analyzer', to: '/analyzer', icon: ScanSearch },
  { label: 'Job match', to: '/job-match', icon: Target },
  { label: 'Cover letters', to: '/cover-letter', icon: Mail },
  { label: 'Billing', to: '/billing', icon: CreditCard },
]
export default function AppShell() {
  const [mobileOpen, setMobileOpen] = useState(false)
  const [menuOpen, setMenuOpen] = useState(false)
  const accountRef = useRef(null)
  const { username, fullName, logout, isStaff } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const displayName = fullName || username || 'Account'
  const initials = displayName.split(/\s+/).filter(Boolean).slice(0, 2).map(part => part[0]).join('').toUpperCase() || 'PR'
  const currentPage = navigation.find(item => item.to === '/' ? location.pathname === '/' : location.pathname.startsWith(item.to))
  function signOut() { setMenuOpen(false); logout(); navigate('/login') }
  useEffect(() => {
    function closeMenu(event) {
      if (accountRef.current && !accountRef.current.contains(event.target)) setMenuOpen(false)
      if (event.key === 'Escape') { setMenuOpen(false); setMobileOpen(false) }
    }
    document.addEventListener('pointerdown', closeMenu)
    document.addEventListener('keydown', closeMenu)
    return () => { document.removeEventListener('pointerdown', closeMenu); document.removeEventListener('keydown', closeMenu) }
  }, [])
  useEffect(() => { setMobileOpen(false); setMenuOpen(false) }, [location.pathname])
  return <div className="app-frame">\n    <a className="skip-link" href="#main-content">Skip to main content</a>
    {mobileOpen && <button className="mobile-backdrop" aria-label="Close navigation" onClick={() => setMobileOpen(false)} />}
    <aside className={'sidebar' + (mobileOpen ? ' sidebar-open' : '')}>
      <NavLink to="/" className="brand-lockup" onClick={() => setMobileOpen(false)}>
        <span className="brand-mark birhan-app-mark" aria-hidden="true"><img src="/birhan-mark.svg" alt="" /></span>
        <span><strong>Birhan</strong><small>Career workspace</small></span>
        <button className="mobile-close icon-button" aria-label="Close navigation" onClick={event => { event.preventDefault(); setMobileOpen(false) }}><X size={18} /></button>
      </NavLink>
      <div className="sidebar-section-label">WORKSPACE</div>
      <nav className="side-nav" aria-label="Main navigation">
        {navigation.map(({ label, to, icon: Icon, end }) => <NavLink key={to} to={to} end={end} className={({ isActive }) => 'side-link' + (isActive ? ' active' : '')} onClick={() => setMobileOpen(false)}><Icon size={17} strokeWidth={1.9} /><span>{label}</span></NavLink>)}
      </nav>
      {isStaff && <div className="sidebar-management"><div className="sidebar-section-label">MANAGEMENT</div><NavLink to="/admin" className={({ isActive }) => 'side-link' + (isActive ? ' active' : '')} onClick={() => setMobileOpen(false)}><ShieldCheck size={17} strokeWidth={1.9} /><span>Administration</span></NavLink></div>}
      <div className="sidebar-spacer" />
      <div className="sidebar-foot">BIRHAN</div>
    </aside>
    <main className="main-column" id="main-content" tabIndex="-1">
      <header className="topbar">
        <button className="mobile-menu icon-button" aria-label="Open navigation" aria-expanded={mobileOpen} onClick={() => setMobileOpen(true)}><Menu size={19} /></button>
        <div className="topbar-context"><span>{currentPage?.label || (location.pathname.startsWith('/admin') ? 'Administration' : 'Career workspace')}</span></div>
        <div className="account-wrap" ref={accountRef}>
          <button className="account-button" onClick={() => setMenuOpen(open => !open)} aria-expanded={menuOpen} aria-haspopup="menu"><span className="avatar">{initials}</span><span className="account-name">{displayName}</span><ChevronDown size={15} /></button>
          {menuOpen && <div className="account-menu" role="menu"><NavLink role="menuitem" to="/profile" onClick={() => setMenuOpen(false)}><UserRound size={16} /><span>Profile</span></NavLink><NavLink role="menuitem" to="/settings" onClick={() => setMenuOpen(false)}><Settings size={16} /><span>Settings</span></NavLink><button type="button" role="menuitem" onClick={signOut}><LogOut size={16} /><span>Sign out</span></button></div>}
        </div>
      </header>
      <div className="page-content"><Outlet /></div>
    </main>
  </div>
}
