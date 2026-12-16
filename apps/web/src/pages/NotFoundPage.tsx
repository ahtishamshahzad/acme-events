import { Link } from 'react-router'

import { EmptyView } from '../components/StatusViews'

/** Shown for unknown URLs and for events that do not exist (API 404). */
export function NotFoundPage({ what = 'page' }: { what?: string }) {
  return (
    <EmptyView title={`This ${what} does not exist`}>
      <Link to="/" className="underline">
        Back to all events
      </Link>
    </EmptyView>
  )
}
