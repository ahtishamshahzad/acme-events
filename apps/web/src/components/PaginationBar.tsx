import { Pagination } from '@heroui/react'

import { pageItems } from '../lib/pagination'

interface PaginationBarProps {
  /** 1-based current page. */
  page: number
  totalPages: number
  onChange: (page: number) => void
  /** e.g. "Showing 11–20 of 34". */
  summary?: string
}

/** HeroUI v3 pagination wired to a 1-based page number. Hidden when there is one page. */
export function PaginationBar({ page, totalPages, onChange, summary }: PaginationBarProps) {
  if (totalPages <= 1) {
    return summary ? <p className="text-sm text-default-500">{summary}</p> : null
  }
  return (
    <Pagination className="flex flex-wrap items-center justify-between gap-3">
      {summary && <Pagination.Summary>{summary}</Pagination.Summary>}
      <Pagination.Content>
        <Pagination.Item>
          <Pagination.Previous isDisabled={page <= 1} onPress={() => onChange(page - 1)}>
            <Pagination.PreviousIcon />
            Previous
          </Pagination.Previous>
        </Pagination.Item>
        {pageItems(page, totalPages).map((item) =>
          typeof item === 'number' ? (
            <Pagination.Item key={item}>
              <Pagination.Link isActive={item === page} onPress={() => onChange(item)}>
                {item}
              </Pagination.Link>
            </Pagination.Item>
          ) : (
            <Pagination.Item key={item}>
              <Pagination.Ellipsis />
            </Pagination.Item>
          ),
        )}
        <Pagination.Item>
          <Pagination.Next isDisabled={page >= totalPages} onPress={() => onChange(page + 1)}>
            Next
            <Pagination.NextIcon />
          </Pagination.Next>
        </Pagination.Item>
      </Pagination.Content>
    </Pagination>
  )
}
