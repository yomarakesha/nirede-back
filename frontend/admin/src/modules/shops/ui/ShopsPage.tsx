import type { SubmitEvent } from 'react'
import { Link, useSearchParams } from 'react-router'
import { useTranslation } from 'react-i18next'
import { PinIcon, PlusIcon, SearchIcon, ShopIcon } from '../../../components/icons'
import { Avatar } from '../../../components/ui/Avatar'
import { buttonStyles } from '../../../components/ui/buttonStyles'
import { ErrorMessage } from '../../../components/ui/ErrorMessage'
import { PageHeader } from '../../../components/ui/PageHeader'
import { Pagination } from '../../../components/ui/Pagination'
import { PremiumBadge } from '../../../components/ui/PremiumBadge'
import { PrimaryCell, RowActions, TableCard, TableEmpty, TableError, TableSkeleton } from '../../../components/ui/Table'
import { cellStyles, headCellStyles, headRowStyles, rowStyles, tableStyles } from '../../../components/ui/tableStyles'
import { formatLocation } from '../../../lib/format'
import { confirmAction } from '../../../stores/dialog'
import type { ShopListItem, ShopLocation } from '../../../types/shop'
import { useDeleteShop, useShops } from '../hooks/useShops'

function describeLocation(location: ShopLocation) {
  if (!location.mall) return location.address_ru ?? '—'

  return formatLocation({
    mall: location.mall.name_ru,
    floor: location.floor,
    row: location.row,
    number: location.number,
  })
}

export function ShopsPage() {
  const { t } = useTranslation()
  const [searchParams, setSearchParams] = useSearchParams()
  const search = searchParams.get('q') ?? ''
  const page = Number(searchParams.get('page')) || 1
  const { data, isPending, error } = useShops(page, search)
  const deleteShop = useDeleteShop()

  function setPage(nextPage: number) {
    setSearchParams(search ? { q: search, page: String(nextPage) } : { page: String(nextPage) })
  }

  function handleSearch(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const query = String(new FormData(event.currentTarget).get('q') ?? '').trim()
    setSearchParams(query ? { q: query } : {})
  }

  async function handleDelete(shop: ShopListItem) {
    const confirmed = await confirmAction({
      title: t('shops.deleteTitle'),
      message: t('form.deleteForever', { name: shop.name }),
      confirmLabel: t('common.delete'),
      danger: true,
    })
    if (!confirmed) return

    deleteShop.mutate(shop.id, {
      onSuccess: () => {
        if (data?.items.length === 1 && page > 1) setPage(page - 1)
      },
    })
  }

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageHeader
        title={t('nav.shops')}
        description={t('shops.description')}
        actions={
          <Link to="/shops/new" className={buttonStyles()}>
            <PlusIcon className="size-4" />
            {t('shops.add')}
          </Link>
        }
      />

      {deleteShop.error && <ErrorMessage error={deleteShop.error} />}

      <TableCard
        toolbar={
          <>
            <form key={search} onSubmit={handleSearch} className="relative w-full sm:w-80">
              <SearchIcon className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-neutral-400" />
              <input
                type="search"
                name="q"
                defaultValue={search}
                placeholder={t('shops.searchPlaceholder')}
                className="h-11 w-full rounded-2xl bg-surface pr-4 pl-10 text-sm outline-none placeholder:text-neutral-500 focus:bg-card focus:ring-2 focus:ring-brand-600 dark:focus:ring-brand-500"
              />
            </form>
            {search && (
              <button
                type="button"
                onClick={() => setSearchParams({})}
                className="text-sm font-semibold text-brand-700 dark:text-brand-300 hover:underline"
              >
                {t('shops.resetSearch')}
              </button>
            )}
            {data && <span className="text-sm text-neutral-500 sm:ml-auto">{t('table.found', { number: data.total })}</span>}
          </>
        }
        footer={data && data.total > 0 && <Pagination page={page} total={data.total} onPageChange={setPage} />}
      >
        {isPending && <TableSkeleton />}
        {error && <TableError error={error} />}
        {data && data.items.length === 0 && (
          <TableEmpty
            icon={ShopIcon}
            title={search ? t('shops.noResults', { query: search }) : t('shops.empty')}
            description={search ? t('shops.noResultsText') : t('shops.emptyText')}
            action={
              !search && (
                <Link to="/shops/new" className={buttonStyles()}>
                  {t('shops.add')}
                </Link>
              )
            }
          />
        )}

        {data && data.items.length > 0 && (
          <div className="overflow-x-auto">
            <table className={tableStyles}>
              <thead>
                <tr className={headRowStyles}>
                  <th className={headCellStyles}>{t('shops.shop')}</th>
                  <th className={headCellStyles}>{t('shops.where')}</th>
                  <th className={headCellStyles}>{t('nav.categories')}</th>
                  <th className={headCellStyles}>
                    <span className="sr-only">{t('table.actions')}</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((shop) => (
                  <tr key={shop.id} className={rowStyles}>
                    <td className={cellStyles}>
                      <PrimaryCell
                        to={`/shops/${shop.id}`}
                        title={shop.name}
                        subtitle={`ID ${shop.id}`}
                        badge={shop.is_premium && <PremiumBadge />}
                        leading={
                          shop.logo_url ? (
                            <img src={shop.logo_url} alt="" className="size-10 shrink-0 rounded-xl object-cover" />
                          ) : (
                            <Avatar name={shop.name} shape="square" tone="brand" />
                          )
                        }
                      />
                    </td>
                    <td className={cellStyles}>
                      {shop.locations.length === 0 && <span className="text-neutral-400">{t('common.notSet')}</span>}
                      <div className="space-y-1">
                        {shop.locations.slice(0, 2).map((location) => (
                          <p key={location.id} className="flex items-center gap-1.5 whitespace-nowrap text-neutral-700">
                            <PinIcon className="size-3.5 shrink-0 text-neutral-400" />
                            {describeLocation(location)}
                          </p>
                        ))}
                        {shop.locations.length > 2 && (
                          <p className="text-xs text-neutral-500">{t('common.andMore', { number: shop.locations.length - 2 })}</p>
                        )}
                      </div>
                    </td>
                    <td className={cellStyles}>
                      {shop.categories.length === 0 && <span className="text-neutral-400">—</span>}
                      <div className="flex max-w-xs flex-wrap gap-1">
                        {shop.categories.slice(0, 2).map((category) => (
                          <span
                            key={category.id}
                            className="rounded-full bg-surface px-2.5 py-1 text-xs font-medium whitespace-nowrap text-neutral-700"
                          >
                            {category.name_ru}
                          </span>
                        ))}
                        {shop.categories.length > 2 && (
                          <span className="rounded-full px-1.5 py-1 text-xs text-neutral-500">
                            +{shop.categories.length - 2}
                          </span>
                        )}
                      </div>
                    </td>
                    <td className={cellStyles}>
                      <RowActions
                        editTo={`/shops/${shop.id}`}
                        onDelete={() => handleDelete(shop)}
                        disabled={deleteShop.isPending}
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
