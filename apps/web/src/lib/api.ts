/**
 * Minimal typed HTTP client for the FastAPI backend.
 *
 * Every request goes to `/api/...`; in development Vite proxies that to
 * http://127.0.0.1:8000 (see vite.config.ts). Non-2xx responses are turned into
 * an `ApiError` carrying the HTTP status and the API's human-readable message.
 *
 * If the user is logged in, the JWT is sent as `Authorization: Bearer <token>`.
 */

import { getToken } from './token-storage'

/** Error thrown for any non-2xx API response. */
export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

/** One entry of FastAPI's 422 validation error list. */
interface ValidationIssue {
  loc: (string | number)[]
  msg: string
}

/**
 * Turn the API's error body into one readable sentence.
 * Our errors look like `{"detail": "Event 4 is full"}`; FastAPI's 422 errors carry a
 * list of issues, which become "employee_email: value is not a valid email address".
 */
function errorMessage(body: unknown, fallback: string): string {
  const detail = (body as { detail?: unknown } | null)?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return (detail as ValidationIssue[])
      .map((issue) => `${issue.loc.slice(1).join('.') || 'request'}: ${issue.msg}`)
      .join('; ')
  }
  return fallback
}

type QueryValue = string | number | undefined | null

/** Build `?a=1&b=x`, skipping empty values so filters can be optional. */
export function toQueryString(params: Record<string, QueryValue>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') search.set(key, String(value))
  }
  const query = search.toString()
  return query ? `?${query}` : ''
}

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'DELETE'
  /** Sent as JSON. */
  json?: unknown
  /** Sent as an HTML form (`application/x-www-form-urlencoded`), used by OAuth2 login. */
  form?: Record<string, string>
  headers?: Record<string, string>
}

/** Called when a request that carried a token gets 401 (expired or invalid session). */
let onUnauthorized: (() => void) | null = null

/** Register what to do when the session is no longer valid (the auth provider logs out). */
export function setUnauthorizedHandler(handler: (() => void) | null) {
  onUnauthorized = handler
}

/** Call the API and return the parsed JSON body (or `undefined` for 204 No Content). */
export async function apiFetch<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json', ...options.headers }
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`

  let body: BodyInit | undefined
  if (options.json !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(options.json)
  } else if (options.form) {
    body = new URLSearchParams(options.form) // fetch sets the urlencoded Content-Type
  }

  const response = await fetch(`/api${path}`, { method: options.method ?? 'GET', headers, body })

  // A 401 while sending a token means the session ended (expired or revoked).
  // A 401 without a token (e.g. a wrong password at login) is just a normal error.
  if (response.status === 401 && token) onUnauthorized?.()

  if (response.status === 204) return undefined as T

  const data: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    throw new ApiError(response.status, errorMessage(data, `Request failed (${response.status})`))
  }
  return data as T
}
