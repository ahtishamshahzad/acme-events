import { Toast } from '@heroui/react'
import { Link, Outlet } from 'react-router'

/** Page frame: top bar, the current page, and the region where toast notifications appear. */
export function Layout() {
  return (
    <div className="min-h-screen bg-default-50">
      <header className="border-b border-default-200 bg-background">
        <nav className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
          <Link to="/" className="text-lg font-semibold">
            Acme Events
          </Link>
          {/* Phase 6D adds login / logout here. */}
        </nav>
      </header>
      <main className="mx-auto max-w-5xl px-6 py-8">
        <Outlet />
      </main>
      <Toast.Provider />
    </div>
  )
}
