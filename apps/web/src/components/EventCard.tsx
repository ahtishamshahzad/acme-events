import { Card } from '@heroui/react'
import { Link } from 'react-router'

import { formatDateTime } from '../lib/format'
import type { Event } from '../lib/types'
import { SeatsChip } from './SeatsChip'

/** Summary of one event in the list; the title links to its detail page. */
export function EventCard({ event }: { event: Event }) {
  return (
    <Card className="h-full">
      <Card.Header>
        <Card.Title>
          <Link to={`/events/${event.id}`} className="hover:underline">
            {event.title}
          </Link>
        </Card.Title>
        <Card.Description>
          {formatDateTime(event.event_date)} · {event.location}
        </Card.Description>
      </Card.Header>
      {event.description && (
        <Card.Content className="line-clamp-2 text-sm text-default-600">
          {event.description}
        </Card.Content>
      )}
      <Card.Footer className="mt-auto flex items-center justify-between">
        <SeatsChip event={event} />
        <span className="text-sm text-default-500">
          {event.registered_count} / {event.max_capacity} registered
        </span>
      </Card.Footer>
    </Card>
  )
}
