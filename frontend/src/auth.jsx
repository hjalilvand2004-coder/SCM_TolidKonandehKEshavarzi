import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, clearToken, getToken, setToken } from './api.js'

const AuthCtx = createContext(null)

export const ROLES = {
  admin:      { name: 'مدیر سامانه', icon: '🛡️', c1: '#a78bfa', c2: '#7c3aed', username: 'admin' },
  producer:   { name: 'تولیدکننده / مدیر مزرعه', icon: '🌾', c1: '#34d399', c2: '#059669', username: 'producer' },
  supervisor: { name: 'سرپرست برداشت', icon: '🧺', c1: '#38bdf8', c2: '#0284c7', username: 'supervisor' },
  worker:     { name: 'کارگر', icon: '👷', c1: '#2dd4bf', c2: '#0d9488', username: 'worker' },
  accountant: { name: 'حسابدار', icon: '🧾', c1: '#fbbf24', c2: '#d97706', username: 'accountant' },
  buyer:      { name: 'خریدار', icon: '🛍️', c1: '#f472b6', c2: '#db2777', username: 'buyer' },
  content:    { name: 'کارشناس محتوا', icon: '✏️', c1: '#f9a8d4', c2: '#c026d3', username: 'content' },
  support:    { name: 'کارشناس پشتیبانی', icon: '🎧', c1: '#93c5fd', c2: '#1d4ed8', username: 'support' },
}

export const DEMO_PASSWORD = 'Keshtyar@1405'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [booting, setBooting] = useState(!!getToken())

  useEffect(() => {
    if (!getToken()) return
    api.get('/api/auth/me')
      .then((d) => setUser(d.user))
      .catch(() => clearToken())
      .finally(() => setBooting(false))
  }, [])

  const login = useCallback(async (username, password, totp_code = '') => {
    const d = await api.post('/api/auth/login', { username, password, totp_code })
    setToken(d.access_token)
    setUser(d.user)
    return d.user
  }, [])

  const logout = useCallback(() => { clearToken(); setUser(null) }, [])

  const value = useMemo(() => ({ user, login, logout, booting }), [user, login, logout, booting])
  return <AuthCtx.Provider value={value}>{children}</AuthCtx.Provider>
}

export const useAuth = () => useContext(AuthCtx)
