import type { TFunction } from 'i18next'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import { ClockIcon, MallIcon, PlusIcon } from '../../../components/icons'
import { ActiveBadge } from '../../../components/ui/ActiveBadge'
import { buttonStyles } from '../../../components/ui/buttonStyles'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { PageHeader } from '../../../components/ui/PageHeader'
import { Pagination } from '../../../components/ui/Pagination'
import {
  CellIcon,
  PrimaryCell,
  RowActions,
  TableCard,
  TableEmpty,
  TableError,
  TableSkeleton,
} from '../../../components/ui/Table'
import { cellStyles, headCellStyles, headRowStyles, rowStyles, tableStyles } from '../../../components/ui/tableStyles'
import { confirmAction } from '../../../stores/dialog'
import type { Mall } from '../../../types/mall'
import { useCityOptions } from '../../cities/hooks/useCities'
import { useDeleteMall, useMalls } from '../hooks/useMalls'

function formatHours(mall: Mall) {
  if (!mall.opens_at || !mall.closes_at) return null
  return `${mall.opens_at.slice(0, 5)}–${mall.closes_at.slice(0, 5)}`
}

function formatLayout(mall: Mall, t: TFunction) {
  if (mall.layout === 'rows') return t('malls.rowsLayout')
  return t('malls.floors', { count: mall.floors_count ?? 0 })
}

export function MallsPage() {
  const { t } = useTranslation()
  const [page, setPage] = useState(1)
  const { data, isPending, error } = useMalls(page)
  const cities = useCityOptions()
  const deleteMall = useDeleteMall()

  function getCityName(cityId: number) {
    return cities.data?.items.find((city) => city.id === cityId)?.name_ru ?? '—'
  }

  async function handleDelete(mall: Mall) {
    const confirmed = await confirmAction({
      title: t('malls.deleteTitle'),
      message: t('form.deleteForever', { name: mall.name_ru }),
      confirmLabel: t('common.delete'),
      danger: true,
    })
    if (!confirmed) return

    deleteMall.mutate(mall.id, {
      onSuccess: () => {
        if (data?.items.length === 1 && page > 1) setPage(page - 1)
      },
    })
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageHeader
        title={t('nav.malls')}
        description={t('malls.description')}
        actions={
          <Link to="/malls/new" className={buttonStyles()}>
            <PlusIcon className="size-4" />
            {t('malls.add')}
          </Link>
        }
      />

      {deleteMall.error && <ErrorMessage error={deleteMall.error} />}

      <TableCard footer={data && data.total > 0 && <Pagination page={page} total={data.total} onPageChange={setPage} />}>
        {isPending && <TableSkeleton />}
        {error && <TableError error={error} />}
        {data && data.items.length === 0 && (
          <TableEmpty
            icon={MallIcon}
            title={t('malls.empty')}
            description={t('malls.emptyText')}
            action={
              <Link to="/malls/new" className={buttonStyles()}>
                {t('malls.add')}
              </Link>
            }
          />
        )}

        {data && data.items.length > 0 && (
          <div className="overflow-x-auto">
            <table className={tableStyles}>
              <thead>
                <tr className={headRowStyles}>
                  <th className={headCellStyles}>{t('malls.mall')}</th>
                  <th className={headCellStyles}>{t('cities.city')}</th>
                  <th className={headCellStyles}>{t('malls.layout')}</th>
                  <th className={headCellStyles}>{t('malls.hours')}</th>
                  <th className={headCellStyles}>{t('table.status')}</th>
                  <th className={headCellStyles}>
                    <span className="sr-only">{t('table.actions')}</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((mall) => {
                  const hours = formatHours(mall)

                  return (
                    <tr key={mall.id} className={rowStyles}>
                      <td className={cellStyles}>
                        <PrimaryCell
                          to={`/malls/${mall.id}`}
                          title={mall.name_ru}
                          subtitle={mall.address_ru}
                          leading={<CellIcon icon={MallIcon} />}
                        />
                      </td>
                      <td className={`${cellStyles} whitespace-nowrap text-neutral-700`}>{getCityName(mall.city_id)}</td>
                      <td className={cellStyles}>
                        <span className="inline-flex rounded-full bg-surface px-2.5 py-1 text-xs font-semibold whitespace-nowrap text-neutral-700">
                          {formatLayout(mall, t)}
                        </span>
                      </td>
                      <td className={`${cellStyles} whitespace-nowrap text-neutral-700`}>
                        {hours ? (
                          <span className="inline-flex items-center gap-1.5">
                            <ClockIcon className="size-3.5 text-neutral-400" />
                            {hours}
                          </span>
                        ) : (
                          <span className="text-neutral-400">{t('malls.hoursNotSet')}</span>
                        )}
                      </td>
                      <td className={cellStyles}>
                        <ActiveBadge active={mall.is_active} />
                      </td>
                      <td className={cellStyles}>
                        <RowActions
                          editTo={`/malls/${mall.id}`}
                          onDelete={() => handleDelete(mall)}
                          disabled={deleteMall.isPending}
                        />
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        )}
      </TableCard>
    </div>
  )
}
