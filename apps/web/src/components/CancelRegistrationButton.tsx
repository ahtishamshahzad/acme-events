import { AlertDialog, Button, toast } from '@heroui/react'
import { useState } from 'react'

import { useCancelRegistration } from '../hooks/mutations'
import type { Registration } from '../lib/types'

interface CancelRegistrationButtonProps {
  eventId: number
  registration: Registration
}

/**
 * "Cancel" button that asks for confirmation in a HeroUI alert dialog (never the
 * browser's blocking window.confirm). The dialog is controlled (`isOpen`) so it stays
 * open while the request runs and can show an error if cancelling fails.
 */
export function CancelRegistrationButton({ eventId, registration }: CancelRegistrationButtonProps) {
  const [isOpen, setIsOpen] = useState(false)
  const cancel = useCancelRegistration(eventId)

  function confirm() {
    cancel.mutate(registration.id, {
      onSuccess: () => {
        setIsOpen(false)
        toast.success('Registration cancelled', {
          description: `${registration.employee_name}'s seat is free again.`,
        })
      },
    })
  }

  return (
    <AlertDialog
      isOpen={isOpen}
      onOpenChange={(open) => {
        setIsOpen(open)
        if (open) cancel.reset() // clear an old error when reopening
      }}
    >
      <Button size="sm" variant="danger-soft">
        Cancel
      </Button>
      <AlertDialog.Backdrop>
        <AlertDialog.Container>
          <AlertDialog.Dialog>
            <AlertDialog.Header>
              <AlertDialog.Icon status="danger" />
              <AlertDialog.Heading>Cancel this registration?</AlertDialog.Heading>
            </AlertDialog.Header>
            <AlertDialog.Body>
              <p>
                {registration.employee_name} ({registration.employee_email}) will lose their
                place. The seat becomes available to others.
              </p>
              {cancel.error && <p className="mt-2 text-danger">{cancel.error.message}</p>}
            </AlertDialog.Body>
            <AlertDialog.Footer>
              <Button variant="tertiary" slot="close" isDisabled={cancel.isPending}>
                Keep registration
              </Button>
              <Button variant="danger" isPending={cancel.isPending} onPress={confirm}>
                Cancel registration
              </Button>
            </AlertDialog.Footer>
          </AlertDialog.Dialog>
        </AlertDialog.Container>
      </AlertDialog.Backdrop>
    </AlertDialog>
  )
}
