import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import { CityIcon, PlusIcon } from '../../../components/icons'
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
import type { City } from '../../../types/city'
import { useCities, useDeleteCity } from '../hooks/useCities'

export function CitiesPage() {
  const { t } = useTranslation()
  const [page, setPage] = useState(1)
  const { data, isPending, error } = useCities(page)
  const deleteCity = useDeleteCity()

  async function handleDelete(city: City) {
    const confirmed = await confirmAction({
      title: t('cities.deleteTitle'),
      message: t('form.deleteForever', { name: city.name_ru }),
      confirmLabel: t('common.delete'),
      danger: true,
    })
    if (!confirmed) return

    deleteCity.mutate(city.id, {
      onSuccess: () => {
        if (data?.items.length === 1 && page > 1) setPage(page - 1)
      },
    })
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageHeader
        title={t('nav.cities')}
        description={t('cities.description')}
        actions={
          <Link to="/cities/new" className={buttonStyles()}>
            <PlusIcon className="size-4" />
            {t('cities.add')}
          </Link>
        }
      />

      {deleteCity.error && <ErrorMessage error={deleteCity.error} />}

      <TableCard footer={data && data.total > 0 && <Pagination page={page} total={data.total} onPageChange={setPage} />}>
        {isPending && <TableSkeleton />}
        {error && <TableError error={error} />}
        {data && data.items.length === 0 && (
          <TableEmpty
            icon={CityIcon}
            title={t('cities.empty')}
            description={t('cities.emptyText')}
            action={
              <Link to="/cities/new" className={buttonStyles()}>
                {t('cities.add')}
              </Link>
            }
          />
        )}

        {data && data.items.length > 0 && (
          <div className="overflow-x-auto">
            <table className={tableStyles}>
              <thead>
                <tr className={headRowStyles}>
                  <th className={headCellStyles}>{t('cities.city')}</th>
                  <th className={headCellStyles}>{t('common.turkmen')}</th>
                  <th className={headCellStyles}>{t('table.status')}</th>
                  <th className={headCellStyles}>
                    <span className="sr-only">{t('table.actions')}</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((city) => (
                  <tr key={city.id} className={rowStyles}>
                    <td className={cellStyles}>
                      <PrimaryCell
                        to={`/cities/${city.id}`}
                        title={city.name_ru}
                        subtitle={`ID ${city.id}`}
                        leading={<CellIcon icon={CityIcon} />}
                      />
                    </td>
                    <td className={`${cellStyles} text-neutral-700`}>{city.name_tk}</td>
                    <td className={cellStyles}>
                      <ActiveBadge active={city.is_active} />
                    </td>
                    <td className={cellStyles}>
                      <RowActions
                        editTo={`/cities/${city.id}`}
                        onDelete={() => handleDelete(city)}
                        disabled={deleteCity.isPending}
                      />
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
