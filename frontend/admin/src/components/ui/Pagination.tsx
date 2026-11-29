import { Trans, useTranslation } from 'react-i18next'
import { PAGE_SIZE } from '../../lib/pagination'
import { ChevronLeftIcon, ChevronRightIcon } from '../icons'

type PaginationProps = {
  page: number
  total: number
  onPageChange: (page: number) => void
}

const pageButton =
  'flex size-9 items-center justify-center rounded-xl text-neutral-600 ring-1 ring-neutral-200 transition hover:bg-surface hover:text-neutral-900 disabled:pointer-events-none disabled:opacity-40'

export function Pagination({ page, total, onPageChange }: PaginationProps) {
  const { t } = useTranslation()
  const pageCount = Math.max(1, Math.ceil(total / PAGE_SIZE))
  const from = total === 0 ? 0 : (page - 1) * PAGE_SIZE + 1
  const to = Math.min(page * PAGE_SIZE, total)

  return (
    <div className="flex items-center justify-between gap-4 border-t border-neutral-200/70 px-6 py-3.5">
      <p className="text-sm text-neutral-500">
        <Trans
          i18nKey="pagination.showing"
          values={{ from, to, total }}
          components={{ bold: <span className="font-semibold text-neutral-900" /> }}
        />
      </p>
      {pageCount > 1 && (
        <div className="flex items-center gap-2">
          <span className="mr-1 text-sm text-neutral-500">
            {page} / {pageCount}
          </span>
          <button
            type="button"
            className={pageButton}
            disabled={page <= 1}
            onClick={() => onPageChange(page - 1)}
            aria-label={t('pagination.previous')}
          >
            <ChevronLeftIcon className="size-4" />
          </button>
          <button
            type="button"
            className={pageButton}
            disabled={page >= pageCount}
            onClick={() => onPageChange(page + 1)}
            aria-label={t('pagination.next')}
          >
            <ChevronRightIcon className="size-4" />
          </button>
        </div>
      )}
    </div>
  )
}
