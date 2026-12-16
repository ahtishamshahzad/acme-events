import { Button, Input, Label, SearchField, TextField } from '@heroui/react'
import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router'

import { EventCard } from '../components/EventCard'
import { PaginationBar } from '../components/PaginationBar'
import { EmptyView, ErrorView, LoadingView } from '../components/StatusViews'
import { useEvents } from '../hooks/queries'
import { useDebouncedValue } from '../hooks/useDebouncedValue'

const PAGE_SIZE = 9

/**
 * Event list with title search, date filter and pagination.
 *
 * The filters live in the URL (?title=…&date=…&page=…), so a filtered view survives a
 * refresh and can be shared as a link. The URL is the single source of truth.
 */
export function EventsPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const title = searchParams.get('title') ?? ''
  const date = searchParams.get('date') ?? ''
  const page = Math.max(1, Number(searchParams.get('page')) || 1)

  // The search box updates instantly; the URL (and the API call) only after 300 ms.
  const [titleInput, setTitleInput] = useState(title)
  const debouncedTitle = useDebouncedValue(titleInput.trim())

  /** Change some filters in the URL; any filter change goes back to page 1. */
  function updateParams(changes: Record<string, string>, resetPage = true) {
    setSearchParams((current) => {
      const next = new URLSearchParams(current)
      for (const [key, value] of Object.entries(changes)) {
        if (value) next.set(key, value)
        else next.delete(key)
      }
      if (resetPage) next.delete('page')
      return next
    })
  }

  useEffect(() => {
    if (debouncedTitle !== title) updateParams({ title: debouncedTitle })
    // Run only when the debounced text changes. Listing `title` (which this effect itself
    // writes to the URL) or `updateParams` (new on every render) would re-run it needlessly.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [debouncedTitle])

  const { data, isPending, isError, error, isFetching } = useEvents({
    skip: (page - 1) * PAGE_SIZE,
    limit: PAGE_SIZE,
    title: title || undefined,
    date: date || undefined,
  })

  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1
  const hasFilters = Boolean(title || date)
  const first = data && data.total > 0 ? data.skip + 1 : 0
  const last = data ? data.skip + data.items.length : 0

  return (
    <section className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold">Upcoming events</h1>
        <p className="text-default-500">Product launches, workshops, team building and more.</p>
      </div>

      <div className="flex flex-wrap items-end gap-4">
        <SearchField className="min-w-64 flex-1" value={titleInput} onChange={setTitleInput}>
          <Label>Search by title</Label>
          <SearchField.Group>
            <SearchField.SearchIcon />
            <SearchField.Input placeholder="e.g. Python" />
            <SearchField.ClearButton />
          </SearchField.Group>
        </SearchField>
        <TextField className="w-48">
          <Label>Date (UTC)</Label>
          <Input
            type="date"
            value={date}
            onChange={(event) => updateParams({ date: event.target.value })}
          />
        </TextField>
        {hasFilters && (
          <Button
            variant="ghost"
            onPress={() => {
              setTitleInput('')
              updateParams({ title: '', date: '' })
            }}
          >
            Clear filters
          </Button>
        )}
      </div>

      {isPending ? (
        <LoadingView label="Loading events…" />
      ) : isError ? (
        <ErrorView title="Could not load events" error={error} />
      ) : data.items.length === 0 ? (
        <EmptyView title={hasFilters ? 'No events match your filters' : 'No events yet'}>
          {hasFilters ? 'Try another title or date.' : 'Events created by colleagues appear here.'}
        </EmptyView>
      ) : (
        <>
          <div
            className={`grid gap-4 sm:grid-cols-2 lg:grid-cols-3 ${isFetching ? 'opacity-60' : ''}`}
          >
            {data.items.map((event) => (
              <EventCard key={event.id} event={event} />
            ))}
          </div>
          <PaginationBar
            page={page}
            totalPages={totalPages}
            onChange={(next) => updateParams({ page: String(next) }, false)}
            summary={`Showing ${first}–${last} of ${data.total}`}
          />
        </>
      )}
    </section>
  )
}
