import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import { ClipboardIcon } from '../../../components/icons'
import { Avatar } from '../../../components/ui/Avatar'
import { StatusBadge } from '../../../components/ui/StatusBadge'
import { TableCard, TableEmpty, TableError, TableSkeleton } from '../../../components/ui/Table'
import { formatDate, formatLocation } from '../../../lib/format'
import type { SellerApplication } from '../../../types/sellerApplication'
import { useMallOptions } from '../../malls/hooks/useMalls'
import { useRecentApplications } from '../hooks/useDashboard'
import { CardHeader } from './CardHeader'

export function RecentApplicationsCard() {
  const { t } = useTranslation()
  const { data, isPending, error } = useRecentApplications()
  const malls = useMallOptions()

  function describePlace(application: SellerApplication) {
    if (!application.mall_id) return application.address ?? '—'
    const mall = malls.data?.items.find((item) => item.id === application.mall_id)
    return formatLocation({
      mall: mall?.name_ru ?? null,
      floor: application.floor,
      row: application.row,
      number: application.number,
    })
  }

  return (
    <TableCard
      toolbar={<CardHeader
          title={t('dashboard.newApplications')}
          linkTo="/seller-applications"
          linkLabel={t('dashboard.allApplications')}
        />}
    >
      {isPending && <TableSkeleton rows={3} />}
      {error && <TableError error={error} />}
      {data && data.items.length === 0 && (
        <TableEmpty
          icon={ClipboardIcon}
          title={t('dashboard.noApplications')}
          description={t('dashboard.noApplicationsText')}
        />
      )}

      {data && data.items.length > 0 && (
        <ul className="divide-y divide-neutral-100">
          {data.items.map((application) => (
            <li key={application.id}>
              <Link
                to="/seller-applications"
                className="flex items-center gap-3 px-6 py-3.5 transition-colors hover:bg-surface/50"
              >
                <Avatar name={application.shop_name} shape="square" tone="brand" />
                <div className="min-w-0 flex-1">
                  <p className="truncate font-semibold text-neutral-900">{application.shop_name}</p>
                  <p className="truncate text-xs text-neutral-500">
                    {describePlace(application)} · {application.contact_phone}
                  </p>
                </div>
                <span className="hidden text-sm whitespace-nowrap text-neutral-500 sm:block">
                  {formatDate(application.created_at)}
                </span>
                <StatusBadge status={application.status} />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </TableCard>
  )
}
