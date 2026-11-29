import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { CheckIcon, ClipboardIcon, CloseIcon, PinIcon } from '../../../components/icons'
import { Avatar } from '../../../components/ui/Avatar'
import { Button } from '../../../components/ui/Button'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { PageHeader } from '../../../components/ui/PageHeader'
import { Pagination } from '../../../components/ui/Pagination'
import { Segmented } from '../../../components/ui/Segmented'
import { StatusBadge } from '../../../components/ui/StatusBadge'
import { TableCard, TableEmpty, TableError, TableSkeleton } from '../../../components/ui/Table'
import { formatDate, formatLocation } from '../../../lib/format'
import { askRejectReason, getStatusFilterOptions, toStatusParam, type StatusFilter } from '../../../lib/moderation'
import type { SellerApplication } from '../../../types/sellerApplication'
import { useCityOptions } from '../../cities/hooks/useCities'
import { useMallOptions } from '../../malls/hooks/useMalls'
import { useRejectSellerApplication, useSellerApplications } from '../hooks/useSellerApplications'
import { ApproveApplicationForm } from './ApproveApplicationForm'

export function SellerApplicationsPage() {
  const { t } = useTranslation()
  const [page, setPage] = useState(1)
  const [filter, setFilter] = useState<StatusFilter>('pending')
  const [approvingId, setApprovingId] = useState<number | null>(null)
  const { data, isPending, error } = useSellerApplications(page, toStatusParam(filter))
  const reject = useRejectSellerApplication()
  const malls = useMallOptions()
  const cities = useCityOptions()

  function describePlace(application: SellerApplication) {
    if (application.mall_id) {
      const mall = malls.data?.items.find((item) => item.id === application.mall_id)
      return formatLocation({
        mall: mall?.name_ru ?? t('sellerApplications.mallNumber', { id: application.mall_id }),
        floor: application.floor,
        row: application.row,
        number: application.number,
      })
    }
    const city = cities.data?.items.find((item) => item.id === application.city_id)
    return [city?.name_ru, application.address].filter(Boolean).join(', ') || '—'
  }

  function handleFilterChange(next: StatusFilter) {
    setFilter(next)
    setPage(1)
    setApprovingId(null)
  }

  async function handleReject(application: SellerApplication) {
    const comment = await askRejectReason()
    if (comment) reject.mutate({ id: application.id, comment })
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <PageHeader title={t('nav.sellerApplications')} description={t('sellerApplications.description')} />

      {reject.error && <ErrorMessage error={reject.error} />}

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
            icon={ClipboardIcon}
            title={filter === 'pending' ? t('sellerApplications.noNew') : t('sellerApplications.empty')}
            description={t('sellerApplications.emptyText')}
          />
        )}

        {data && data.items.length > 0 && (
          <ul className="divide-y divide-neutral-100">
            {data.items.map((application) => (
              <li key={application.id} className="space-y-4 px-6 py-5">
                <div className="flex flex-wrap items-start justify-between gap-4">
                  <div className="flex items-start gap-3">
                    <Avatar name={application.shop_name} shape="square" tone="brand" />
                    <div className="space-y-1">
                      <p className="font-semibold text-neutral-900">{application.shop_name}</p>
                      <p className="flex items-center gap-1.5 text-sm text-neutral-600">
                        <PinIcon className="size-3.5 text-neutral-400" />
                        {describePlace(application)}
                      </p>
                      <p className="text-sm text-neutral-500">
                        {application.contact_phone} · {t('sellerApplications.sentOn', { date: formatDate(application.created_at) })}
                      </p>
                    </div>
                  </div>

                  <div className="flex flex-col items-end gap-2">
                    <StatusBadge status={application.status} />
                    {application.admin_comment && (
                      <p className="max-w-64 text-right text-xs text-neutral-500">{application.admin_comment}</p>
                    )}
                  </div>
                </div>

                {application.status === 'pending' && approvingId !== application.id && (
                  <div className="flex gap-2 pl-[52px]">
                    <Button size="sm" onClick={() => setApprovingId(application.id)}>
                      <CheckIcon className="size-4" />
                      {t('moderation.approve')}
                    </Button>
                    <Button
                      size="sm"
                      variant="secondary"
                      disabled={reject.isPending}
                      onClick={() => handleReject(application)}
                    >
                      <CloseIcon className="size-4" />
                      {t('moderation.reject')}
                    </Button>
                  </div>
                )}

                {approvingId === application.id && (
                  <ApproveApplicationForm application={application} onCancel={() => setApprovingId(null)} />
                )}
              </li>
            ))}
          </ul>
        )}
      </TableCard>
    </div>
  )
}
