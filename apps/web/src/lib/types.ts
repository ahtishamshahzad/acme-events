/**
 * TypeScript mirrors of the API's Pydantic response schemas (apps/api/app/schemas.py).
 * Dates arrive as ISO-8601 strings in JSON, so they are typed as `string` here.
 */

export interface Event {
  id: number
  title: string
  description: string | null
  event_date: string
  location: string
  max_capacity: number
  registered_count: number
  seats_left: number
  created_at: string
  updated_at: string
}

export interface Registration {
  id: number
  event_id: number
  employee_name: string
  employee_email: string
  registered_at: string
}

/** One page of a list endpoint: `{items, total, skip, limit}`. */
export interface Page<T> {
  items: T[]
  total: number
  skip: number
  limit: number
}

/** Query parameters accepted by `GET /events`. */
export interface EventFilters {
  skip?: number
  limit?: number
  title?: string
  /** Calendar day `YYYY-MM-DD` (UTC). */
  date?: string
}
