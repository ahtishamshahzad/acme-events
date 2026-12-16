/**
 * Where the access token lives between page loads.
 *
 * localStorage keeps the user logged in across refreshes and is simple for a demo.
 * Trade-off: any script running on the page can read it, so an XSS bug could leak the
 * token. Production apps often prefer an httpOnly cookie set by the server instead.
 */
const TOKEN_KEY = 'acme.accessToken'

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function saveToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken(): void {
  localStorage.removeItem(TOKEN_KEY)
}
