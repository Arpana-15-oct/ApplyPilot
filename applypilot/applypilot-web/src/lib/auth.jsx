import { useCallback, useEffect, useMemo, useState } from 'react'
import { AuthContext } from './authContext'
import { getMe, getToken, login as apiLogin, register as apiRegister, setToken } from './api'

// Keeps track of who is signed in. `user` is undefined while we check, null when signed out.
export function AuthProvider({ children }) {
  const [user, setUser] = useState(getToken() ? undefined : null)

  useEffect(() => {
    if (!getToken()) return
    getMe()
      .then(setUser)
      .catch(() => {
        setToken(null)
        setUser(null)
      })
  }, [])

  // api.js announces an expired token
  useEffect(() => {
    const out = () => {
      setToken(null)
      setUser(null)
    }
    window.addEventListener('applypilot:signed-out', out)
    return () => window.removeEventListener('applypilot:signed-out', out)
  }, [])

  const finish = useCallback((result) => {
    setToken(result.token)
    setUser(result.user)
  }, [])

  const value = useMemo(
    () => ({
      user,
      signIn: async (email, password) => finish(await apiLogin({ email, password })),
      signUp: async (email, password, name) => finish(await apiRegister({ email, password, name })),
      signOut: () => {
        setToken(null)
        setUser(null)
      },
    }),
    [user, finish],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
