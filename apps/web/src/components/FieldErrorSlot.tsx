import { FieldError } from '@heroui/react'

/**
 * A field's validation message, with its line always reserved. Without the reserved
 * space, the message vanishing when the field loses focus moves the submit button up
 * between mouse-down and mouse-up, and the first click after fixing an error is lost.
 */
export function FieldErrorSlot() {
  return (
    <div className="min-h-5">
      <FieldError />
    </div>
  )
}
