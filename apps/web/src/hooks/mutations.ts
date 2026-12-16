/**
 * TanStack Query mutations (writes). After a successful write we "invalidate" the
 * cached queries it affects, so TanStack Query refetches them and every screen showing
 * seats or attendees updates automatically — no manual state syncing.
 */
import { useMutation, useQueryClient } from '@tanstack/react-query'

import { cancelRegistration, registerForEvent, type RegistrationInput } from '../lib/events-api'
import { queryKeys } from './queries'

/** Refetch everything about one event (details + attendees) and all event lists (seat counts). */
function useInvalidateEvent(eventId: number) {
  const queryClient = useQueryClient()
  return () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: queryKeys.event(eventId) }),
      queryClient.invalidateQueries({ queryKey: ['events', 'list'] }),
    ])
}

export function useRegisterForEvent(eventId: number) {
  const invalidate = useInvalidateEvent(eventId)
  return useMutation({
    mutationFn: (input: RegistrationInput) => registerForEvent(eventId, input),
    onSuccess: invalidate,
  })
}

export function useCancelRegistration(eventId: number) {
  const invalidate = useInvalidateEvent(eventId)
  return useMutation({
    mutationFn: (registrationId: number) => cancelRegistration(registrationId),
    onSuccess: invalidate,
  })
}
