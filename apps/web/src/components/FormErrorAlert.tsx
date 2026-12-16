import { Alert } from '@heroui/react'

/** The API's error message (e.g. 401 wrong password, 409 conflict, 422 field errors) under a form. */
export function FormErrorAlert({ title, error }: { title: string; error: Error | null }) {
  if (!error) return null
  return (
    <Alert status="danger">
      <Alert.Indicator />
      <Alert.Content>
        <Alert.Title>{title}</Alert.Title>
        <Alert.Description>{error.message}</Alert.Description>
      </Alert.Content>
    </Alert>
  )
}
