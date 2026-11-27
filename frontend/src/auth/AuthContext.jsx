import { createContext, useContext, useEffect, useState } from 'react'
import { authApi } from '../api/auth'
import { accountApi } from '../api/account'
const AuthContext = createContext(null)
function readSession() {
  return { access: localStorage.getItem('prospira.access'), refresh: localStorage.getItem('prospira.refresh'), username: localStorage.getItem('prospira.username'), fullName: localStorage.getItem('prospira.fullName') || '', isStaff: false, isSuperuser: false, profileLoaded: false }
}
function profileName(profile, fallback = '') {
  return [profile?.first_name, profile?.last_name].filter(Boolean).join(' ').trim() || fallback
}
export function AuthProvider({ children }) {
  const [session, setSession] = useState(readSession)
  function saveSession(tokens, username, profile = {}) {
    const fullName = profileName(profile, username)
    localStorage.setItem('prospira.access', tokens.access)
    localStorage.setItem('prospira.refresh', tokens.refresh)
    localStorage.setItem('prospira.username', username)
    if (fullName) localStorage.setItem('prospira.fullName', fullName)
    setSession({ access: tokens.access, refresh: tokens.refresh, username, fullName, isStaff: Boolean(profile.is_staff), isSuperuser: Boolean(profile.is_superuser), profileLoaded: true })
  }
  async function login(credentials) {
    const tokens = await authApi.login(credentials)
    localStorage.setItem('prospira.access', tokens.access)
    localStorage.setItem('prospira.refresh', tokens.refresh)
    localStorage.setItem('prospira.username', credentials.username)
    let profile = {}
    try { profile = await accountApi.getProfile() } catch { /* API requests report connection failures. */ }
    saveSession(tokens, profile.username || credentials.username, profile)
  }
  async function loginWithGoogle(credential) {
    const tokens = await authApi.google(credential)
    let profile = {}
    try { profile = await accountApi.getProfile() } catch { /* Profile loads on the next app render. */ }
    saveSession(tokens, profile.username || '', profile)
  }
  async function register(details) { await authApi.register(details); await login({ username: details.username, password: details.password }) }
  function logout() {
    ;['prospira.access', 'prospira.refresh', 'prospira.username', 'prospira.fullName'].forEach(key => localStorage.removeItem(key))
    setSession({ access: null, refresh: null, username: null, fullName: '', isStaff: false, isSuperuser: false, profileLoaded: true })
  }
  useEffect(() => {
    let active = true
    if (session.access && !session.profileLoaded) accountApi.getProfile().then(profile => {
      if (!active) return
      const fullName = profileName(profile, session.username || '')
      if (fullName) localStorage.setItem('prospira.fullName', fullName)
      setSession(current => ({ ...current, username: profile.username || current.username, fullName, isStaff: Boolean(profile.is_staff), isSuperuser: Boolean(profile.is_superuser), profileLoaded: true }))
    }).catch(() => { if (active) setSession(current => ({ ...current, profileLoaded: true })) })
    return () => { active = false }
  }, [session.access, session.profileLoaded])
  useEffect(() => {
    window.addEventListener('prospira:session-expired', logout)
    return () => window.removeEventListener('prospira:session-expired', logout)
  }, [])
  return <AuthContext.Provider value={{ ...session, isAuthenticated: Boolean(session.access), login, loginWithGoogle, register, logout }}>{children}</AuthContext.Provider>
}
export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used within AuthProvider')
  return context
}
