/** Functions for the /events and registrations endpoints (read side). */
import { apiFetch, toQueryString } from './api'
import type { Event, EventFilters, Page, Registration } from './types'

export function listEvents(filters: EventFilters): Promise<Page<Event>> {
  return apiFetch(`/events${toQueryString({ ...filters })}`)
}

export function getEvent(eventId: number): Promise<Event> {
  return apiFetch(`/events/${eventId}`)
}

export function listRegistrations(
  eventId: number,
  page: { skip: number; limit: number },
): Promise<Page<Registration>> {
  return apiFetch(`/events/${eventId}/registrations${toQueryString(page)}`)
}
