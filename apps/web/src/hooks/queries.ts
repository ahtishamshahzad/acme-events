/**
 * TanStack Query hooks: each one caches an API call under a "query key".
 * Mutations (6C/6D) invalidate these keys so lists refresh automatically.
 */
import { keepPreviousData, useQuery } from '@tanstack/react-query'

import { getEvent, listEvents, listRegistrations } from '../lib/events-api'
import type { EventFilters } from '../lib/types'

/** Central query keys, so reads and invalidations always use the same names. */
export const queryKeys = {
  events: ['events'] as const,
  eventList: (filters: EventFilters) => ['events', 'list', filters] as const,
  event: (eventId: number) => ['events', 'detail', eventId] as const,
  registrations: (eventId: number, skip: number, limit: number) =>
    ['events', 'detail', eventId, 'registrations', { skip, limit }] as const,
}

export function useEvents(filters: EventFilters) {
  return useQuery({
    queryKey: queryKeys.eventList(filters),
    queryFn: () => listEvents(filters),
    // Keep showing the current page while the next one loads (no flicker on paging).
    placeholderData: keepPreviousData,
  })
}

export function useEvent(eventId: number) {
  return useQuery({ queryKey: queryKeys.event(eventId), queryFn: () => getEvent(eventId) })
}

export function useRegistrations(eventId: number, skip: number, limit: number) {
  return useQuery({
    queryKey: queryKeys.registrations(eventId, skip, limit),
    queryFn: () => listRegistrations(eventId, { skip, limit }),
    placeholderData: keepPreviousData,
  })
}
