/** Pure pagination helpers (kept out of component files for React fast refresh). */

export type PageItem = number | 'ellipsis-start' | 'ellipsis-end'

/** Page numbers to show: all of them when few, otherwise first, last and the neighbours. */
export function pageItems(current: number, total: number): PageItem[] {
  if (total <= 7) return Array.from({ length: total }, (_, i) => i + 1)
  const items: PageItem[] = [1]
  const start = Math.max(2, current - 1)
  const end = Math.min(total - 1, current + 1)
  if (start > 2) items.push('ellipsis-start')
  for (let page = start; page <= end; page++) items.push(page)
  if (end < total - 1) items.push('ellipsis-end')
  items.push(total)
  return items
}
