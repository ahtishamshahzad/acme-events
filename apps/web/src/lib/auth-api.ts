/** Functions for the /auth endpoints. */
import { apiFetch } from './api'
import type { User } from './types'

export interface SignupInput {
  email: string
  full_name: string
  password: string
}

interface TokenResponse {
  access_token: string
  token_type: 'bearer'
}

/** OAuth2 password flow: the API expects form fields `username` (our email) and `password`. */
export async function login(email: string, password: string): Promise<string> {
  const token = await apiFetch<TokenResponse>('/auth/login', {
    method: 'POST',
    form: { username: email, password },
  })
  return token.access_token
}

export function signup(input: SignupInput): Promise<User> {
  return apiFetch('/auth/register', { method: 'POST', json: input })
}

export function getCurrentUser(): Promise<User> {
  return apiFetch('/auth/me')
}
