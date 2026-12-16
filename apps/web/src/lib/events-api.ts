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

/** Body of `POST /events/{id}/registrations`. */
export interface RegistrationInput {
  employee_name: string
  employee_email: string
}

export function registerForEvent(eventId: number, input: RegistrationInput): Promise<Registration> {
  return apiFetch(`/events/${eventId}/registrations`, { method: 'POST', json: input })
}

export function cancelRegistration(registrationId: number): Promise<void> {
  return apiFetch(`/registrations/${registrationId}`, { method: 'DELETE' })
}
