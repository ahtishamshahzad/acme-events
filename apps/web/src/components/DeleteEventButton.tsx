import { AlertDialog, Button, toast } from '@heroui/react'
import { useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router'

import { useDeleteEvent } from '../hooks/mutations'
import { queryKeys } from '../hooks/queries'
import type { Event } from '../lib/types'

/** "Delete event" with a confirmation dialog. Its registrations go too (ON DELETE CASCADE). */
export function DeleteEventButton({ event }: { event: Event }) {
  const [isOpen, setIsOpen] = useState(false)
  const remove = useDeleteEvent(event.id)
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  function confirm() {
    remove.mutate(undefined, {
      onSuccess: () => {
        setIsOpen(false)
        navigate('/', { replace: true })
        // Drop the cached details only after leaving the page, or it would refetch → 404.
        queryClient.removeQueries({ queryKey: queryKeys.event(event.id) })
        toast.success('Event deleted', { description: event.title })
      },
    })
  }

  return (
    <AlertDialog
      isOpen={isOpen}
      onOpenChange={(open) => {
        setIsOpen(open)
        if (open) remove.reset()
      }}
    >
      <Button size="sm" variant="danger-soft">
        Delete
      </Button>
      <AlertDialog.Backdrop>
        <AlertDialog.Container>
          <AlertDialog.Dialog>
            <AlertDialog.Header>
              <AlertDialog.Icon status="danger" />
              <AlertDialog.Heading>Delete “{event.title}”?</AlertDialog.Heading>
            </AlertDialog.Header>
            <AlertDialog.Body>
              <p>
                This permanently removes the event
                {event.registered_count > 0 &&
                  ` and its ${event.registered_count} registration${event.registered_count === 1 ? '' : 's'}`}
                . This cannot be undone.
              </p>
              {remove.error && <p className="mt-2 text-danger">{remove.error.message}</p>}
            </AlertDialog.Body>
            <AlertDialog.Footer>
              <Button variant="tertiary" slot="close" isDisabled={remove.isPending}>
                Keep event
              </Button>
              <Button variant="danger" isPending={remove.isPending} onPress={confirm}>
                Delete event
              </Button>
            </AlertDialog.Footer>
          </AlertDialog.Dialog>
        </AlertDialog.Container>
      </AlertDialog.Backdrop>
    </AlertDialog>
  )
}
