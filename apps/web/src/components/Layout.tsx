import { Button, Toast, buttonVariants } from '@heroui/react'
import { Link, Outlet } from 'react-router'

import { useAuth } from '../auth/auth-context'

/** Page frame: top bar with the account menu, the current page, and the toast region. */
export function Layout() {
  return (
    <div className="min-h-screen bg-default-50">
      <header className="border-b border-default-200 bg-background">
        <nav className="mx-auto flex max-w-5xl items-center justify-between gap-4 px-6 py-4">
          <Link to="/" className="text-lg font-semibold">
            Acme Events
          </Link>
          <AccountMenu />
        </nav>
      </header>
      <main className="mx-auto max-w-5xl px-6 py-8">
        <Outlet />
      </main>
      <Toast.Provider />
    </div>
  )
}

function AccountMenu() {
  const { user, isLoading, logout } = useAuth()
  if (isLoading) return null

  if (!user) {
    return (
      <div className="flex items-center gap-2">
        <Link to="/login" className={buttonVariants({ variant: 'ghost', size: 'sm' })}>
          Log in
        </Link>
        <Link to="/signup" className={buttonVariants({ variant: 'primary', size: 'sm' })}>
          Sign up
        </Link>
      </div>
    )
  }

  return (
    <div className="flex items-center gap-3">
      <Link to="/events/new" className={buttonVariants({ variant: 'primary', size: 'sm' })}>
        New event
      </Link>
      <span className="hidden text-sm text-default-500 sm:inline" title={user.email}>
        {user.full_name}
      </span>
      <Button size="sm" variant="ghost" onPress={logout}>
        Log out
      </Button>
    </div>
  )
}
