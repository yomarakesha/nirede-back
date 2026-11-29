import { Fragment } from 'react'
import { Trans, useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import { CheckIcon } from '../../../components/icons'
import { Meter } from '../../../components/ui/Meter'
import { useCategoryOptions } from '../../categories/hooks/useCategories'
import { useMallOptions } from '../../malls/hooks/useMalls'
import { useShopOptions } from '../../shops/hooks/useShops'
import { getCatalogHealth } from '../catalogHealth'

const EXAMPLES = 3

export function CatalogHealthCard() {
  const { t } = useTranslation()
  const shops = useShopOptions()
  const malls = useMallOptions()
  const categories = useCategoryOptions()

  const isLoaded = shops.data && malls.data && categories.data
  const rows = isLoaded ? getCatalogHealth(shops.data.items, malls.data.items, categories.data.items) : []

  return (
    <section className="rounded-3xl bg-card p-6 shadow-sm ring-1 shadow-black/5 ring-neutral-200/70">
      <h2 className="text-base font-bold text-neutral-900">{t('dashboard.health.title')}</h2>
      <p className="mt-1 text-sm text-neutral-500">{t('dashboard.health.text')}</p>

      {!isLoaded && (
        <div className="mt-5 space-y-5">
          {[0, 1, 2, 3].map((index) => (
            <div key={index} className="space-y-2">
              <span className="block h-3 w-2/3 rounded-full bg-surface motion-safe:animate-pulse" />
              <span className="block h-2 rounded-full bg-surface motion-safe:animate-pulse" />
            </div>
          ))}
        </div>
      )}

      {isLoaded && (
        <ul className="mt-5 space-y-5">
          {rows.map((row) => {
            const percent = Math.round((row.filled / row.total) * 100)
            const rest = row.missing.length - EXAMPLES

            return (
              <li key={row.label} className="space-y-2">
                <div className="flex items-baseline justify-between gap-3 text-sm">
                  <span className="font-medium text-neutral-800">{t(row.label)}</span>
                  <span className="whitespace-nowrap text-neutral-500">
                    <Trans
                      i18nKey="dashboard.health.filledOf"
                      values={{ filled: row.filled, total: row.total, percent }}
                      components={{ bold: <span className="font-semibold text-neutral-900" /> }}
                    />
                  </span>
                </div>
                <Meter label={t(row.label)} value={row.filled} max={row.total} />
                {row.missing.length === 0 ? (
                  <p className="flex items-center gap-1 text-xs font-medium text-brand-700 dark:text-brand-300">
                    <CheckIcon className="size-3.5" />
                    {t('dashboard.health.allFilled')}
                  </p>
                ) : (
                  <p className="text-xs text-neutral-500">
                    {t('dashboard.health.missing')}{' '}
                    {row.missing.slice(0, EXAMPLES).map((item, index) => (
                      <Fragment key={item.id}>
                        {index > 0 && ', '}
                        <Link to={item.to} className="font-medium text-brand-700 dark:text-brand-300 hover:underline">
                          {item.name}
                        </Link>
                      </Fragment>
                    ))}
                    {rest > 0 && ` ${t('dashboard.health.andMore', { number: rest })}`}
                  </p>
                )}
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
