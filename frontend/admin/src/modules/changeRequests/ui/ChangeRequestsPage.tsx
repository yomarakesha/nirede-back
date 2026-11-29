import type { TFunction } from 'i18next'
import { useState } from 'react'
import { Link } from 'react-router'
import { useTranslation } from 'react-i18next'
import { CheckIcon, CloseIcon, EditIcon, PercentIcon, ShopIcon } from '../../../components/icons'
import { Button } from '../../../components/ui/Button'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { PageHeader } from '../../../components/ui/PageHeader'
import { Pagination } from '../../../components/ui/Pagination'
import { Segmented } from '../../../components/ui/Segmented'
import { Select } from '../../../components/ui/Select'
import { StatusBadge } from '../../../components/ui/StatusBadge'
import { CellIcon, TableCard, TableEmpty, TableError, TableSkeleton } from '../../../components/ui/Table'
import { headCellStyles, headRowStyles, tableStyles } from '../../../components/ui/tableStyles'
import { cn } from '../../../lib/cn'
import { formatDate } from '../../../lib/format'
import { askRejectReason, getStatusFilterOptions, toStatusParam, type StatusFilter } from '../../../lib/moderation'
import type { ChangeEntityType, ChangeRequest } from '../../../types/changeRequest'
import { formatValue, getFieldLabel } from '../formatChange'
import { useApproveChangeRequest, useChangeRequests, useRejectChangeRequest } from '../hooks/useChangeRequests'

type EntityFilter = 'all' | ChangeEntityType

function entityLink(changeRequest: ChangeRequest, t: TFunction) {
  const id = changeRequest.entity_id
  if (changeRequest.entity_type === 'shop') {
    return { to: `/shops/${id}`, label: t('changeRequests.shopNumber', { id }), icon: ShopIcon }
  }
  return { to: `/promotions/${id}`, label: t('changeRequests.promotionNumber', { id }), icon: PercentIcon }
}

export function ChangeRequestsPage() {
  const { t } = useTranslation()
  const entityOptions: { value: EntityFilter; label: string }[] = [
    { value: 'all', label: t('changeRequests.entityAll') },
    { value: 'shop', label: t('changeRequests.entityShops') },
    { value: 'promotion', label: t('changeRequests.entityPromotions') },
  ]
  const [page, setPage] = useState(1)
  const [filter, setFilter] = useState<StatusFilter>('pending')
  const [entityFilter, setEntityFilter] = useState<EntityFilter>('all')
  const { data, isPending, error } = useChangeRequests(
    page,
    toStatusParam(filter),
    entityFilter === 'all' ? undefined : entityFilter,
  )
  const approve = useApproveChangeRequest()
  const reject = useRejectChangeRequest()

  const actionError = approve.error ?? reject.error
  const isBusy = approve.isPending || reject.isPending

  async function handleReject(changeRequest: ChangeRequest) {
    const comment = await askRejectReason()
    if (comment) reject.mutate({ id: changeRequest.id, comment })
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <PageHeader
        title={t('nav.changeRequests')}
        description={t('changeRequests.description')}
      />

      {actionError && <ErrorMessage error={actionError} />}

      <TableCard
        toolbar={
          <>
            <Segmented
              label={t('table.status')}
              options={getStatusFilterOptions()}
              value={filter}
              onChange={(next) => {
                setFilter(next)
                setPage(1)
              }}
              className="w-full max-w-xl"
            />
            <Select
              ariaLabel={t('changeRequests.type')}
              options={entityOptions}
              value={entityFilter}
              onChange={(next) => {
                setEntityFilter(next)
                setPage(1)
              }}
              size="lg"
              className="w-full sm:w-60"
            />
          </>
        }
        footer={data && data.total > 0 && <Pagination page={page} total={data.total} onPageChange={setPage} />}
      >
        {isPending && <TableSkeleton />}
        {error && <TableError error={error} />}
        {data && data.items.length === 0 && (
          <TableEmpty
            icon={EditIcon}
            title={filter === 'pending' ? t('changeRequests.noNew') : t('changeRequests.empty')}
            description={t('changeRequests.emptyText')}
          />
        )}

        {data && data.items.length > 0 && (
          <ul className="divide-y divide-neutral-100">
            {data.items.map((changeRequest) => {
              const link = entityLink(changeRequest, t)

              return (
                <li key={changeRequest.id} className="space-y-4 px-6 py-5">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="flex items-center gap-3">
                      <CellIcon icon={link.icon} />
                      <div>
                        <Link to={link.to} className="font-semibold text-neutral-900 hover:text-brand-700 dark:hover:text-brand-300">
                          {link.label}
                        </Link>
                        <p className="text-sm text-neutral-500">
                          {t('changeRequests.sentBy', { date: formatDate(changeRequest.created_at), author: changeRequest.author_id })}
                        </p>
                      </div>
                    </div>
                    <div className="flex flex-col items-end gap-2">
                      <StatusBadge status={changeRequest.status} />
                      {changeRequest.admin_comment && (
                        <p className="max-w-64 text-right text-xs text-neutral-500">{changeRequest.admin_comment}</p>
                      )}
                    </div>
                  </div>

                  <div className="overflow-x-auto rounded-2xl ring-1 ring-neutral-200/70">
                    <table className={tableStyles}>
                      <thead>
                        <tr className={headRowStyles}>
                          <th className={headCellStyles}>{t('changeRequests.field')}</th>
                          <th className={headCellStyles}>{t('changeRequests.current')}</th>
                          <th className={headCellStyles}>{t('changeRequests.next')}</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-neutral-100">
                        {Object.entries(changeRequest.payload).map(([field, newValue]) => {
                          const oldValue = formatValue(changeRequest.current?.[field])
                          const nextValue = formatValue(newValue)
                          const changed = oldValue !== nextValue

                          return (
                            <tr key={field}>
                              <td className="px-4 py-3 font-medium whitespace-nowrap text-neutral-700 first:pl-6">
                                {getFieldLabel(field)}
                              </td>
                              <td className="px-4 py-3 break-all text-neutral-500">
                                <span className={cn(changed && 'line-through decoration-rose-300')}>{oldValue}</span>
                              </td>
                              <td className="px-4 py-3 break-all last:pr-6">
                                <span
                                  className={cn(
                                    changed
                                      ? 'rounded-md bg-brand-50 px-1.5 py-0.5 font-semibold text-brand-700 dark:text-brand-300'
                                      : 'text-neutral-500',
                                  )}
                                >
                                  {nextValue}
                                </span>
                              </td>
                            </tr>
                          )
                        })}
                      </tbody>
                    </table>
                  </div>

                  {changeRequest.status === 'pending' && (
                    <div className="flex gap-2">
                      <Button size="sm" disabled={isBusy} onClick={() => approve.mutate(changeRequest.id)}>
                        <CheckIcon className="size-4" />
                        {t('changeRequests.apply')}
                      </Button>
                      <Button size="sm" variant="secondary" disabled={isBusy} onClick={() => handleReject(changeRequest)}>
                        <CloseIcon className="size-4" />
                        {t('moderation.reject')}
                      </Button>
                    </div>
                  )}
                </li>
              )
            })}
          </ul>
        )}
      </TableCard>
    </div>
  )
}
