import { createContext, useContext, useEffect, useState } from 'react'
import { authApi } from '../api/auth'
import { accountApi } from '../api/account'

const AuthContext = createContext(null)
function readSession() {
  return { access: localStorage.getItem('prospira.access'), refresh: localStorage.getItem('prospira.refresh'), username: localStorage.getItem('prospira.username'), isStaff: false, isSuperuser: false, profileLoaded: false }
}
export function AuthProvider({ children }) {
  const [session, setSession] = useState(readSession)
  function saveSession(tokens, username, profile = {}) {
    localStorage.setItem('prospira.access', tokens.access)
    localStorage.setItem('prospira.refresh', tokens.refresh)
    localStorage.setItem('prospira.username', username)
    setSession({ access: tokens.access, refresh: tokens.refresh, username, isStaff: Boolean(profile.is_staff), isSuperuser: Boolean(profile.is_superuser), profileLoaded: true })
  }
  async function login(credentials) {
    const tokens = await authApi.login(credentials)
    localStorage.setItem('prospira.access', tokens.access)
    localStorage.setItem('prospira.refresh', tokens.refresh)
    localStorage.setItem('prospira.username', credentials.username)
    let profile = {}
    try { profile = await accountApi.getProfile() } catch { /* Protected API calls surface connection errors. */ }
    saveSession(tokens, credentials.username, profile)
  }
  async function register(details) {
    await authApi.register(details)
    await login({ username: details.username, password: details.password })
  }
  function logout() {
    localStorage.removeItem('prospira.access'); localStorage.removeItem('prospira.refresh'); localStorage.removeItem('prospira.username')
    setSession({ access: null, refresh: null, username: null, isStaff: false, isSuperuser: false, profileLoaded: true })
  }
  useEffect(() => {
    let active = true
    if (session.access && !session.profileLoaded) accountApi.getProfile().then(profile => {
      if (active) setSession(current => ({ ...current, isStaff: Boolean(profile.is_staff), isSuperuser: Boolean(profile.is_superuser), profileLoaded: true }))
    }).catch(() => { if (active) setSession(current => ({ ...current, profileLoaded: true })) })
    return () => { active = false }
  }, [session.access, session.profileLoaded])
  useEffect(() => {
    window.addEventListener('prospira:session-expired', logout)
    return () => window.removeEventListener('prospira:session-expired', logout)
  }, [])
  return <AuthContext.Provider value={{ ...session, isAuthenticated: Boolean(session.access), login, register, logout }}>{children}</AuthContext.Provider>
}
export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used within AuthProvider')
  return context
}
