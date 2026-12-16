import { Chip } from '@heroui/react'

import type { Event } from '../lib/types'

/** "12 seats left" in green, amber when nearly full (≤ 20 %), red "Full" at zero. */
export function SeatsChip({ event }: { event: Pick<Event, 'seats_left' | 'max_capacity'> }) {
  const { seats_left: left, max_capacity: capacity } = event
  if (left <= 0) return <Chip color="danger">Full</Chip>
  const color = left / capacity <= 0.2 ? 'warning' : 'success'
  return (
    <Chip color={color}>
      {left} {left === 1 ? 'seat' : 'seats'} left
    </Chip>
  )
}
