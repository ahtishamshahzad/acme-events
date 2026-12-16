import { Navigate, Outlet, useLocation } from 'react-router'

import { useAuth } from '../auth/auth-context'
import { LoadingView } from './StatusViews'

/**
 * Wraps routes that need a logged-in user. Visitors are sent to /login, which brings
 * them back here afterwards (the original address travels in the navigation state).
 *
 * This is only for a good experience: the real protection is the API, which rejects
 * create/update/delete without a valid token no matter what the browser does.
 */
export function ProtectedRoute() {
  const { user, isLoading } = useAuth()
  const location = useLocation()

  if (isLoading) return <LoadingView label="Checking your session…" />
  if (!user) {
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />
  }
  return <Outlet />
}
