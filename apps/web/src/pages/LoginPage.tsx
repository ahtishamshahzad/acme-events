import { Button, Card, Form, Input, Label, TextField } from '@heroui/react'
import { useState, type FormEvent } from 'react'
import { Link, Navigate, useLocation, useNavigate } from 'react-router'

import { useAuth } from '../auth/auth-context'
import { FieldErrorSlot } from '../components/FieldErrorSlot'
import { FormErrorAlert } from '../components/FormErrorAlert'

/** Where to go after logging in: the protected page that sent us here, or the home page. */
function useReturnTo(): string {
  const state = useLocation().state as { from?: string } | null
  return state?.from ?? '/'
}

/** Email + password login (OAuth2 password flow: the API returns a JWT). */
export function LoginPage() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const returnTo = useReturnTo()
  const [error, setError] = useState<Error | null>(null)
  const [isPending, setIsPending] = useState(false)

  if (user) return <Navigate to={returnTo} replace />

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    setError(null)
    setIsPending(true)
    try {
      await login(String(data.get('email')).trim(), String(data.get('password')))
      navigate(returnTo, { replace: true })
    } catch (err) {
      setError(err as Error)
    } finally {
      setIsPending(false)
    }
  }

  return (
    <Card className="mx-auto max-w-md">
      <Card.Header>
        <Card.Title className="text-xl">Log in</Card.Title>
        <Card.Description>Log in to create, edit and delete events.</Card.Description>
      </Card.Header>
      <Card.Content>
        <Form className="flex flex-col gap-2" onSubmit={handleSubmit}>
          <TextField name="email" type="email" isRequired autoComplete="email">
            <Label>Email</Label>
            <Input placeholder="you@acme.com" />
            <FieldErrorSlot />
          </TextField>
          <TextField name="password" type="password" isRequired autoComplete="current-password">
            <Label>Password</Label>
            <Input />
            <FieldErrorSlot />
          </TextField>
          <FormErrorAlert title="Could not log in" error={error} />
          <Button type="submit" variant="primary" isPending={isPending} className="mt-2">
            Log in
          </Button>
        </Form>
      </Card.Content>
      <Card.Footer className="text-sm text-default-500">
        No account yet?&nbsp;
        <Link to="/signup" state={{ from: returnTo }} className="text-accent hover:underline">
          Sign up
        </Link>
      </Card.Footer>
    </Card>
  )
}
