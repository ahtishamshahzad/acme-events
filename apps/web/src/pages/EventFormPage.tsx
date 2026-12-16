import { Button, Card, Form, Input, Label, TextArea, TextField, toast } from '@heroui/react'
import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router'

import { FieldErrorSlot } from '../components/FieldErrorSlot'
import { FormErrorAlert } from '../components/FormErrorAlert'
import { ErrorView, LoadingView } from '../components/StatusViews'
import { useCreateEvent, useUpdateEvent } from '../hooks/mutations'
import { useEvent } from '../hooks/queries'
import { ApiError } from '../lib/api'
import { fromDateTimeLocal, toDateTimeLocal } from '../lib/format'
import type { Event, EventInput } from '../lib/types'
import { NotFoundPage } from './NotFoundPage'

/** `/events/new` creates; `/events/:eventId/edit` loads the event and edits it. Login required. */
export function EventFormPage() {
  const { eventId } = useParams()
  if (eventId === undefined) return <EventForm />
  const id = Number(eventId)
  if (!Number.isInteger(id) || id < 1) return <NotFoundPage />
  return <EditEvent eventId={id} />
}

function EditEvent({ eventId }: { eventId: number }) {
  const { data: event, isPending, isError, error } = useEvent(eventId)
  if (isPending) return <LoadingView label="Loading event…" />
  if (isError) {
    if (error instanceof ApiError && error.status === 404) return <NotFoundPage what="event" />
    return <ErrorView title="Could not load this event" error={error} />
  }
  return <EventForm event={event} />
}

/** Read the form into the API's request body. */
function readForm(form: HTMLFormElement): EventInput {
  const data = new FormData(form)
  const description = String(data.get('description') ?? '').trim()
  return {
    title: String(data.get('title')).trim(),
    description: description || null,
    event_date: fromDateTimeLocal(String(data.get('event_date'))),
    location: String(data.get('location')).trim(),
    max_capacity: Number(data.get('max_capacity')),
  }
}

/**
 * The same form for create and edit; `event` is the one being edited.
 * The browser enforces the same limits as the API schemas (required, lengths,
 * capacity 1–10000, a future date when creating), and anything the API still rejects
 * (422 validation, 409 "capacity below current registrations") is shown in an alert.
 */
function EventForm({ event }: { event?: Event }) {
  const navigate = useNavigate()
  const create = useCreateEvent()
  const update = useUpdateEvent(event?.id ?? 0)
  const mutation = event ? update : create
  // Earliest allowed date when creating: "now", read once when the form opens (not on every render).
  const [minDate] = useState(() => toDateTimeLocal(new Date().toISOString()))

  function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    mutation.mutate(readForm(e.currentTarget), {
      onSuccess: (saved) => {
        toast.success(event ? 'Event updated' : 'Event created', { description: saved.title })
        navigate(`/events/${saved.id}`)
      },
    })
  }

  const cancelTo = event ? `/events/${event.id}` : '/'

  return (
    <Card className="mx-auto max-w-2xl">
      <Card.Header>
        <Card.Title className="text-xl">{event ? 'Edit event' : 'New event'}</Card.Title>
        <Card.Description>
          {event ? `Changes are saved to “${event.title}”.` : 'Fill in the details of the event.'}
        </Card.Description>
      </Card.Header>
      <Card.Content>
        <Form className="flex flex-col gap-2" onSubmit={handleSubmit}>
          <TextField name="title" isRequired maxLength={200} defaultValue={event?.title}>
            <Label>Title</Label>
            <Input placeholder="Python Async Workshop" />
            <FieldErrorSlot />
          </TextField>
          <TextField name="description" maxLength={2000} defaultValue={event?.description ?? ''}>
            <Label>Description</Label>
            <TextArea rows={4} placeholder="What is it about? Who should come?" />
            <FieldErrorSlot />
          </TextField>
          <div className="grid gap-4 sm:grid-cols-2">
            <TextField
              name="event_date"
              type="datetime-local"
              isRequired
              defaultValue={event ? toDateTimeLocal(event.event_date) : undefined}
            >
              <Label>Date and time</Label>
              {/* Creating needs a future date (API rule); editing keeps whatever it was. */}
              <Input min={event ? undefined : minDate} />
              <FieldErrorSlot />
            </TextField>
            <TextField
              name="max_capacity"
              type="number"
              isRequired
              defaultValue={String(event?.max_capacity ?? 20)}
            >
              <Label>Maximum attendees</Label>
              <Input min={1} max={10000} step={1} />
              <FieldErrorSlot />
            </TextField>
          </div>
          <TextField name="location" isRequired maxLength={200} defaultValue={event?.location}>
            <Label>Location</Label>
            <Input placeholder="Training Room 2, Lahore" />
            <FieldErrorSlot />
          </TextField>

          <FormErrorAlert title="Could not save the event" error={mutation.error} />

          <div className="mt-2 flex gap-3">
            <Button type="submit" variant="primary" isPending={mutation.isPending}>
              {event ? 'Save changes' : 'Create event'}
            </Button>
            <Link to={cancelTo} className="self-center text-sm text-default-500 hover:underline">
              Cancel
            </Link>
          </div>
        </Form>
      </Card.Content>
    </Card>
  )
}
