import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import api, { onAuthLost, tokens } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(Boolean(tokens.access || tokens.refresh))

  const loadMe = useCallback(async () => {
    if (!tokens.access && !tokens.refresh) {
      setUser(null)
      setLoading(false)
      return null
    }
    try {
      const { data } = await api.get('/auth/me/')
      setUser(data)
      return data
    } catch (error) {
      // Only an authentication failure invalidates the session; a network
      // error or server restart must not log the user out.
      if (error.response?.status === 401) tokens.clear()
      setUser(null)
      return null
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => { loadMe() }, [loadMe])
  useEffect(() => onAuthLost(() => setUser(null)), [])

  const login = useCallback(async (username, password) => {
    const { data } = await api.post('/auth/login/', { username, password })
    tokens.set({ access: data.access, refresh: data.refresh })
    setUser(data.user)
    return data.user
  }, [])

  const register = useCallback(async (payload) => {
    const { data } = await api.post('/auth/register/', payload)
    tokens.set({ access: data.access, refresh: data.refresh })
    setUser(data.user)
    return data.user
  }, [])

  const logout = useCallback(async () => {
    const refresh = tokens.refresh
    tokens.clear()
    setUser(null)
    if (refresh) {
      try { await api.post('/auth/logout/', { refresh }) } catch { /* token already invalid */ }
    }
  }, [])

  const value = useMemo(
    () => ({ user, loading, login, register, logout, refreshUser: loadMe, setUser }),
    [user, loading, login, register, logout, loadMe],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
