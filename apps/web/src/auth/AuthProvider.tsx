import { toast } from '@heroui/react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'

import { setUnauthorizedHandler } from '../lib/api'
import { getCurrentUser, login as apiLogin, signup as apiSignup, type SignupInput } from '../lib/auth-api'
import { clearToken, getToken, saveToken } from '../lib/token-storage'
import { AuthContext, type AuthContextValue } from './auth-context'

const ME_KEY = ['auth', 'me'] as const

/**
 * Holds the login state for the whole app.
 *
 * - The JWT is kept in localStorage (see token-storage.ts); apiFetch reads it from there
 *   and sends it as a Bearer header, so this provider never passes the token around.
 * - Who the token belongs to comes from `GET /auth/me`, cached by TanStack Query.
 * - If the API ever answers 401 to a request that carried a token, the session is over
 *   (expired or invalid): we log out and tell the user.
 */
export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [token, setToken] = useState<string | null>(getToken)

  const me = useQuery({
    queryKey: ME_KEY,
    queryFn: getCurrentUser,
    enabled: token !== null,
    staleTime: Infinity, // the profile does not change while logged in
    retry: false,
  })

  const logout = useCallback(() => {
    clearToken()
    setToken(null)
    queryClient.removeQueries({ queryKey: ['auth'] })
  }, [queryClient])

  useEffect(() => {
    setUnauthorizedHandler(() => {
      if (!getToken()) return // already logged out (several requests can fail at once)
      logout()
      toast.danger('Your session has ended', { description: 'Please log in again.' })
    })
    return () => setUnauthorizedHandler(null)
  }, [logout])

  const login = useCallback(
    async (email: string, password: string) => {
      const newToken = await apiLogin(email, password)
      saveToken(newToken)
      queryClient.removeQueries({ queryKey: ['auth'] }) // never show a previous user's profile
      setToken(newToken)
    },
    [queryClient],
  )

  const signup = useCallback(
    async (input: SignupInput) => {
      await apiSignup(input)
      await login(input.email, input.password)
    },
    [login],
  )

  const value = useMemo<AuthContextValue>(
    () => ({
      user: token ? (me.data ?? null) : null,
      isLoading: token !== null && me.isPending,
      login,
      signup,
      logout,
    }),
    [token, me.data, me.isPending, login, signup, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
