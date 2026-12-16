import { Button, Card, Form, Input, Label, TextField } from '@heroui/react'
import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router'

import { useAuth } from '../auth/auth-context'
import { FieldErrorSlot } from '../components/FieldErrorSlot'
import { FormErrorAlert } from '../components/FormErrorAlert'

/** Create an account (`POST /auth/register`), then log in automatically. */
export function SignupPage() {
  const { user, signup } = useAuth()
  const navigate = useNavigate()
  const returnTo = (useLocation().state as { from?: string } | null)?.from ?? '/'
  const [error, setError] = useState<Error | null>(null)
  const [isPending, setIsPending] = useState(false)

  if (user) return <Navigate to={returnTo} replace />

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    setError(null)
    setIsPending(true)
    try {
      await signup({
        full_name: String(data.get('full_name')).trim(),
        email: String(data.get('email')).trim(),
        password: String(data.get('password')),
      })
      navigate(returnTo, { replace: true })
    } catch (err) {
      setError(err as Error) // e.g. 409 "email already registered"
    } finally {
      setIsPending(false)
    }
  }

  return (
    <Card className="mx-auto max-w-md">
      <Card.Header>
        <Card.Title className="text-xl">Create an account</Card.Title>
        <Card.Description>Organisers need an account to manage events.</Card.Description>
      </Card.Header>
      <Card.Content>
        <Form className="flex flex-col gap-2" onSubmit={handleSubmit}>
          <TextField name="full_name" isRequired maxLength={120} autoComplete="name">
            <Label>Full name</Label>
            <Input placeholder="Ayesha Khan" />
            <FieldErrorSlot />
          </TextField>
          <TextField name="email" type="email" isRequired autoComplete="email">
            <Label>Work email</Label>
            <Input placeholder="you@acme.com" />
            <FieldErrorSlot />
          </TextField>
          {/* Same limits as the API's UserCreate schema (8–128 characters). */}
          <TextField name="password" type="password" isRequired minLength={8} maxLength={128} autoComplete="new-password">
            <Label>Password</Label>
            <Input placeholder="At least 8 characters" />
            <FieldErrorSlot />
          </TextField>
          <FormErrorAlert title="Could not create the account" error={error} />
          <Button type="submit" variant="primary" isPending={isPending} className="mt-2">
            Sign up
          </Button>
        </Form>
      </Card.Content>
      <Card.Footer className="text-sm text-default-500">
        Already have an account?&nbsp;
        <Link to="/login" state={{ from: returnTo }} className="text-accent hover:underline">
          Log in
        </Link>
      </Card.Footer>
    </Card>
  )
}
