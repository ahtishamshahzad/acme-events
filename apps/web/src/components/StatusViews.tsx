/** The three non-data states every page must handle: loading, error and empty. */
import { Alert, EmptyState, Spinner } from '@heroui/react'
import type { ReactNode } from 'react'

export function LoadingView({ label = 'Loading…' }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-3 py-16 text-default-500">
      <Spinner />
      <span>{label}</span>
    </div>
  )
}

export function ErrorView({ title = 'Something went wrong', error }: { title?: string; error: unknown }) {
  const message = error instanceof Error ? error.message : 'Unexpected error'
  return (
    <Alert status="danger">
      <Alert.Indicator />
      <Alert.Content>
        <Alert.Title>{title}</Alert.Title>
        <Alert.Description>{message}</Alert.Description>
      </Alert.Content>
    </Alert>
  )
}

export function EmptyView({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <EmptyState className="py-16 text-center">
      <p className="font-medium">{title}</p>
      {children && <div className="mt-1 text-sm text-default-500">{children}</div>}
    </EmptyState>
  )
}
