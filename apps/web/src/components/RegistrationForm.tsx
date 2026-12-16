import { Alert, Button, Card, FieldError, Form, Input, Label, TextField, toast } from '@heroui/react'
import type { FormEvent } from 'react'

import { useRegisterForEvent } from '../hooks/mutations'
import { ApiError } from '../lib/api'

/**
 * Validation message with its line always reserved. Without the reserved space, the
 * message vanishing when the field loses focus moves the Register button up between
 * mouse-down and mouse-up, and the first click after fixing an error is lost.
 */
function FieldErrorSlot() {
  return (
    <div className="min-h-5">
      <FieldError />
    </div>
  )
}

interface RegistrationFormProps {
  eventId: number
  isFull: boolean
}

/**
 * "Register for this event" form.
 *
 * The browser checks required fields and the email format first (React Aria native
 * validation); the API then enforces the business rules, and its messages — "already
 * registered" or "event is full" (409) — stay in an alert under the form until the next
 * attempt. Success is a short-lived toast, so it cannot go stale after a cancellation.
 */
export function RegistrationForm({ eventId, isFull }: RegistrationFormProps) {
  const register = useRegisterForEvent(eventId)

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    const input = {
      employee_name: String(data.get('employee_name') ?? '').trim(),
      employee_email: String(data.get('employee_email') ?? '').trim(),
    }
    register.mutate(input, {
      onSuccess: (registration) => {
        toast.success('Registered', {
          description: `${registration.employee_name} has a place at this event.`,
        })
        form.reset()
      },
    })
  }

  const error = register.error
  const isConflict = error instanceof ApiError && error.status === 409

  return (
    <Card>
      <Card.Header>
        <Card.Title>Register for this event</Card.Title>
        <Card.Description>
          {isFull ? 'This event is full.' : 'Reserve your place with your work email.'}
        </Card.Description>
      </Card.Header>
      <Card.Content>
        <Form className="flex flex-col gap-4" onSubmit={handleSubmit}>
          <div className="grid gap-4 sm:grid-cols-2">
            <TextField name="employee_name" isRequired maxLength={120} isDisabled={isFull}>
              <Label>Full name</Label>
              <Input placeholder="Ayesha Khan" />
              <FieldErrorSlot />
            </TextField>
            <TextField name="employee_email" type="email" isRequired isDisabled={isFull}>
              <Label>Work email</Label>
              <Input placeholder="ayesha.khan@acme.com" />
              <FieldErrorSlot />
            </TextField>
          </div>
          <div>
            <Button type="submit" variant="primary" isDisabled={isFull} isPending={register.isPending}>
              Register
            </Button>
          </div>
        </Form>

        {error && (
          <Alert status={isConflict ? 'warning' : 'danger'} className="mt-4">
            <Alert.Indicator />
            <Alert.Content>
              <Alert.Title>{isConflict ? 'Could not register' : 'Something went wrong'}</Alert.Title>
              <Alert.Description>{error.message}</Alert.Description>
            </Alert.Content>
          </Alert>
        )}
      </Card.Content>
    </Card>
  )
}
