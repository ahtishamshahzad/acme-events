/** Display helpers. Dates are shown in the viewer's own time zone. */

const dateTimeFormat = new Intl.DateTimeFormat(undefined, {
  dateStyle: 'medium',
  timeStyle: 'short',
})

/** "20 Mar 2027, 10:00" (exact format depends on the browser's locale). */
export function formatDateTime(iso: string): string {
  return dateTimeFormat.format(new Date(iso))
}

const pad = (n: number) => String(n).padStart(2, '0')

/** ISO date → the "YYYY-MM-DDTHH:mm" local-time string an `<input type="datetime-local">` expects. */
export function toDateTimeLocal(iso: string): string {
  const d = new Date(iso)
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

/**
 * A datetime-local value (the user's local time, no timezone) → ISO-8601 in UTC with "Z".
 * The API requires a timezone (`AwareDatetime`), so we must never send the bare value.
 */
export function fromDateTimeLocal(value: string): string {
  return new Date(value).toISOString()
}
