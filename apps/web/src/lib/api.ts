/**
 * Minimal typed HTTP client for the FastAPI backend.
 *
 * Every request goes to `/api/...`; in development Vite proxies that to
 * http://127.0.0.1:8000 (see vite.config.ts). Non-2xx responses are turned into
 * an `ApiError` carrying the HTTP status and the API's human-readable message.
 */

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
  headers?: Record<string, string>
}

/** Call the API and return the parsed JSON body (or `undefined` for 204 No Content). */
export async function apiFetch<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json', ...options.headers }
  if (options.json !== undefined) headers['Content-Type'] = 'application/json'

  const response = await fetch(`/api${path}`, {
    method: options.method ?? 'GET',
    headers,
    body: options.json !== undefined ? JSON.stringify(options.json) : undefined,
  })

  if (response.status === 204) return undefined as T

  const body: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    throw new ApiError(response.status, errorMessage(body, `Request failed (${response.status})`))
  }
  return body as T
}
