import { useCallback, useEffect, useMemo, useState } from 'react'
import { AUTH_TOKEN_KEY } from '../services/api'
import { authService } from '../services/authService'
import { AuthContext } from './contexts'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [isLoading, setIsLoading] = useState(() => Boolean(localStorage.getItem(AUTH_TOKEN_KEY)))

  const refreshSession = useCallback(async () => {
    const token = localStorage.getItem(AUTH_TOKEN_KEY)
    if (!token) {
      setUser(null)
      setIsLoading(false)
      return null
    }

    setIsLoading(true)
    try {
      const currentUser = await authService.getCurrentUser()
      setUser(currentUser)
      return currentUser
    } catch {
      localStorage.removeItem(AUTH_TOKEN_KEY)
      setUser(null)
      return null
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    const token = localStorage.getItem(AUTH_TOKEN_KEY)
    if (!token) return undefined

    let active = true
    authService
      .getCurrentUser()
      .then((currentUser) => {
        if (active) setUser(currentUser)
      })
      .catch(() => {
        localStorage.removeItem(AUTH_TOKEN_KEY)
        if (active) setUser(null)
      })
      .finally(() => {
        if (active) setIsLoading(false)
      })

    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    const handleUnauthorized = () => setUser(null)
    window.addEventListener('docmind:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('docmind:unauthorized', handleUnauthorized)
  }, [])

  const login = useCallback(async (credentials) => {
    const data = await authService.login(credentials)
    if (data?.user) {
      setUser(data.user)
    } else {
      await refreshSession()
    }
    return data
  }, [refreshSession])

  const register = useCallback(async (payload) => {
    const data = await authService.register(payload)
    if (data?.user) {
      setUser(data.user)
    } else {
      await refreshSession()
    }
    return data
  }, [refreshSession])

  const logout = useCallback(async () => {
    try {
      await authService.logout()
    } catch {
      localStorage.removeItem(AUTH_TOKEN_KEY)
    } finally {
      setUser(null)
    }
  }, [])

  const value = useMemo(
    () => ({
      user,
      isAuthenticated: Boolean(user),
      isLoading,
      login,
      register,
      logout,
      refreshSession,
    }),
    [user, isLoading, login, register, logout, refreshSession]
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
