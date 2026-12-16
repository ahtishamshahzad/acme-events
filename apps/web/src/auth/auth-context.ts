/**
 * The shape of "who is logged in", shared through React context.
 * Kept apart from AuthProvider.tsx so that file exports only components (fast refresh).
 */
import { createContext, useContext } from 'react'

import type { SignupInput } from '../lib/auth-api'
import type { User } from '../lib/types'

export interface AuthContextValue {
  /** The logged-in user, or null for a visitor. */
  user: User | null
  /** True while a saved token is being checked with `GET /auth/me` on page load. */
  isLoading: boolean
  login: (email: string, password: string) => Promise<void>
  /** Create the account, then log straight in. */
  signup: (input: SignupInput) => Promise<void>
  logout: () => void
}

export const AuthContext = createContext<AuthContextValue | null>(null)

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used inside <AuthProvider>')
  return value
}
