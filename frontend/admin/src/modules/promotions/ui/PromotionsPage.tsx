import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import { CheckIcon, CloseIcon, PercentIcon, PlusIcon } from '../../../components/icons'
import { buttonStyles } from '../../../components/ui/buttonStyles'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { PageHeader } from '../../../components/ui/PageHeader'
import { Pagination } from '../../../components/ui/Pagination'
import { Segmented } from '../../../components/ui/Segmented'
import { StatusBadge } from '../../../components/ui/StatusBadge'
import {
  PrimaryCell,
  RowActionButton,
  RowActions,
  TableCard,
  TableEmpty,
  TableError,
  TableSkeleton,
} from '../../../components/ui/Table'
import { cellStyles, headCellStyles, headRowStyles, rowStyles, tableStyles } from '../../../components/ui/tableStyles'
import { formatDate } from '../../../lib/format'
import { askRejectReason, getStatusFilterOptions, toStatusParam, type StatusFilter } from '../../../lib/moderation'
import { confirmAction } from '../../../stores/dialog'
import type { Promotion } from '../../../types/promotion'
import {
  useApprovePromotion,
  useDeletePromotion,
  usePromotions,
  useRejectPromotion,
} from '../hooks/usePromotions'
import { PromotionThumb } from './PromotionThumb'

export function PromotionsPage() {
  const { t } = useTranslation()
  const [page, setPage] = useState(1)
  const [filter, setFilter] = useState<StatusFilter>('all')
  const { data, isPending, error } = usePromotions(page, toStatusParam(filter))
  const approve = useApprovePromotion()
  const reject = useRejectPromotion()
  const deletePromotion = useDeletePromotion()

  const actionError = approve.error ?? reject.error ?? deletePromotion.error
  const isBusy = approve.isPending || reject.isPending || deletePromotion.isPending

  function handleFilterChange(next: StatusFilter) {
    setFilter(next)
    setPage(1)
  }

  async function handleReject(promotion: Promotion) {
    const comment = await askRejectReason()
    if (comment) reject.mutate({ id: promotion.id, comment })
  }

  async function handleDelete(promotion: Promotion) {
    const confirmed = await confirmAction({
      title: t('promotions.deleteTitle'),
      message: t('form.deleteForever', { name: promotion.title_ru }),
      confirmLabel: t('common.delete'),
      danger: true,
    })
    if (!confirmed) return

    deletePromotion.mutate(promotion.id, {
      onSuccess: () => {
        if (data?.items.length === 1 && page > 1) setPage(page - 1)
      },
    })
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageHeader
        title={t('nav.promotions')}
        description={t('promotions.description')}
        actions={
          <Link to="/promotions/new" className={buttonStyles()}>
            <PlusIcon className="size-4" />
            {t('promotions.add')}
          </Link>
        }
      />

      {actionError && <ErrorMessage error={actionError} />}

      <TableCard
        toolbar={
          <>
            <Segmented
              label={t('table.status')}
              options={getStatusFilterOptions()}
              value={filter}
              onChange={handleFilterChange}
              className="w-full max-w-xl"
            />
            {data && <span className="text-sm text-neutral-500 sm:ml-auto">{t('table.found', { number: data.total })}</span>}
          </>
        }
        footer={data && data.total > 0 && <Pagination page={page} total={data.total} onPageChange={setPage} />}
      >
        {isPending && <TableSkeleton />}
        {error && <TableError error={error} />}
        {data && data.items.length === 0 && (
          <TableEmpty
            icon={PercentIcon}
            title={filter === 'pending' ? t('promotions.allChecked') : t('promotions.empty')}
            description={
              filter === 'pending'
                ? t('promotions.allCheckedText')
                : t('promotions.emptyText')
            }
          />
        )}

        {data && data.items.length > 0 && (
          <div className="overflow-x-auto">
            <table className={tableStyles}>
              <thead>
                <tr className={headRowStyles}>
                  <th className={headCellStyles}>{t('promotions.promotion')}</th>
                  <th className={headCellStyles}>{t('promotions.period')}</th>
                  <th className={headCellStyles}>{t('table.status')}</th>
                  <th className={headCellStyles}>
                    <span className="sr-only">{t('table.actions')}</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((promotion) => (
                  <tr key={promotion.id} className={rowStyles}>
                    <td className={cellStyles}>
                      <PrimaryCell
                        to={`/promotions/${promotion.id}`}
                        title={promotion.title_ru}
                        subtitle={promotion.shop.name}
                        leading={<PromotionThumb promotion={promotion} />}
                      />
                    </td>
                    <td className={`${cellStyles} whitespace-nowrap text-neutral-700`}>
                      {formatDate(promotion.starts_at)} — {formatDate(promotion.ends_at)}
                    </td>
                    <td className={cellStyles}>
                      <StatusBadge status={promotion.status} />
                      {promotion.admin_comment && (
                        <p className="mt-1 max-w-56 truncate text-xs text-neutral-500" title={promotion.admin_comment}>
                          {promotion.admin_comment}
                        </p>
                      )}
                    </td>
                    <td className={cellStyles}>
                      <RowActions
                        editTo={`/promotions/${promotion.id}`}
                        onDelete={() => handleDelete(promotion)}
                        disabled={isBusy}
                      >
                        {promotion.status !== 'approved' && (
                          <RowActionButton
                            label={t('moderation.approve')}
                            icon={CheckIcon}
                            tone="success"
                            disabled={isBusy}
                            onClick={() => approve.mutate(promotion.id)}
                          />
                        )}
                        {promotion.status !== 'rejected' && (
                          <RowActionButton
                            label={t('moderation.reject')}
                            icon={CloseIcon}
                            tone="danger"
                            disabled={isBusy}
                            onClick={() => handleReject(promotion)}
                          />
                        )}
                      </RowActions>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </TableCard>
    </div>
  )
}
