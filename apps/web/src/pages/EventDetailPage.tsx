import { Card } from '@heroui/react'
import { useState } from 'react'
import { Link, useParams } from 'react-router'

import { CancelRegistrationButton } from '../components/CancelRegistrationButton'
import { PaginationBar } from '../components/PaginationBar'
import { RegistrationForm } from '../components/RegistrationForm'
import { SeatsChip } from '../components/SeatsChip'
import { EmptyView, ErrorView, LoadingView } from '../components/StatusViews'
import { useEvent, useRegistrations } from '../hooks/queries'
import { ApiError } from '../lib/api'
import { formatDateTime } from '../lib/format'
import { NotFoundPage } from './NotFoundPage'

const REGISTRATIONS_PAGE_SIZE = 10

/** One event's details, a registration form and the list of attendees (with cancel). */
export function EventDetailPage() {
  const eventId = Number(useParams().eventId)
  if (!Number.isInteger(eventId) || eventId < 1) return <NotFoundPage />
  return <EventDetail eventId={eventId} />
}

function EventDetail({ eventId }: { eventId: number }) {
  const { data: event, isPending, isError, error } = useEvent(eventId)

  if (isPending) return <LoadingView label="Loading event…" />
  if (isError) {
    if (error instanceof ApiError && error.status === 404) return <NotFoundPage what="event" />
    return <ErrorView title="Could not load this event" error={error} />
  }

  return (
    <section className="flex flex-col gap-6">
      <Link to="/" className="text-sm text-default-500 hover:underline">
        ← All events
      </Link>

      <Card>
        <Card.Header>
          <Card.Title className="text-2xl">{event.title}</Card.Title>
          <Card.Description>
            {formatDateTime(event.event_date)} · {event.location}
          </Card.Description>
        </Card.Header>
        {event.description && (
          <Card.Content className="whitespace-pre-line">{event.description}</Card.Content>
        )}
        <Card.Footer className="flex items-center gap-3">
          <SeatsChip event={event} />
          <span className="text-sm text-default-500">
            {event.registered_count} of {event.max_capacity} places taken
          </span>
        </Card.Footer>
      </Card>

      <RegistrationForm eventId={eventId} isFull={event.seats_left <= 0} />
      <RegistrationList eventId={eventId} />
    </section>
  )
}

function RegistrationList({ eventId }: { eventId: number }) {
  const [page, setPage] = useState(1)
  const skip = (page - 1) * REGISTRATIONS_PAGE_SIZE
  const { data, isPending, isError, error } = useRegistrations(
    eventId,
    skip,
    REGISTRATIONS_PAGE_SIZE,
  )

  return (
    <Card>
      <Card.Header>
        <Card.Title>Attendees</Card.Title>
        {data && <Card.Description>{data.total} registered</Card.Description>}
      </Card.Header>
      <Card.Content>
        {isPending ? (
          <LoadingView label="Loading attendees…" />
        ) : isError ? (
          <ErrorView title="Could not load attendees" error={error} />
        ) : data.items.length === 0 ? (
          <EmptyView title="No one has registered yet" />
        ) : (
          <ul className="divide-y divide-default-200">
            {data.items.map((registration) => (
              <li key={registration.id} className="flex flex-wrap justify-between gap-2 py-3">
                <div>
                  <p className="font-medium">{registration.employee_name}</p>
                  <p className="text-sm text-default-500">{registration.employee_email}</p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="text-sm text-default-500">
                    {formatDateTime(registration.registered_at)}
                  </span>
                  <CancelRegistrationButton eventId={eventId} registration={registration} />
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card.Content>
      {data && (
        <Card.Footer>
          <PaginationBar
            page={page}
            totalPages={Math.max(1, Math.ceil(data.total / REGISTRATIONS_PAGE_SIZE))}
            onChange={setPage}
          />
        </Card.Footer>
      )}
    </Card>
  )
}
