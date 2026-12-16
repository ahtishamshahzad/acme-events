/** Display helpers. Dates are shown in the viewer's own time zone. */

const dateTimeFormat = new Intl.DateTimeFormat(undefined, {
  dateStyle: 'medium',
  timeStyle: 'short',
})

/** "20 Mar 2027, 10:00" (exact format depends on the browser's locale). */
export function formatDateTime(iso: string): string {
  return dateTimeFormat.format(new Date(iso))
}
