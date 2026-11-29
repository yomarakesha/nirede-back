import type { TFunction } from 'i18next'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { MallIcon, ShopIcon, StarIcon, UsersIcon } from '../../../components/icons'
import { Meter } from '../../../components/ui/Meter'
import { PageHeader } from '../../../components/ui/PageHeader'
import { formatWeekdayDate } from '../../../lib/format'
import { useAuthStore } from '../../../stores/auth'
import { useCityOptions } from '../../cities/hooks/useCities'
import { useMallOptions } from '../../malls/hooks/useMalls'
import { useShopOptions } from '../../shops/hooks/useShops'
import { usePendingCounts, useUserCounts } from '../hooks/useDashboard'
import { CatalogHealthCard } from './CatalogHealthCard'
import { ModerationHero } from './ModerationHero'
import { PendingPromotionsCard } from './PendingPromotionsCard'
import { RecentApplicationsCard } from './RecentApplicationsCard'
import { StatTile } from './StatTile'

function getGreeting(hour: number, t: TFunction) {
  if (hour >= 5 && hour < 12) return t('dashboard.morning')
  if (hour >= 12 && hour < 18) return t('dashboard.afternoon')
  if (hour >= 18 && hour < 23) return t('dashboard.evening')
  return t('dashboard.night')
}

export function HomePage() {
  const { t } = useTranslation()
  const [now] = useState(() => new Date())
  const userName = useAuthStore((state) => state.user?.name)
  const pending = usePendingCounts()
  const users = useUserCounts()
  const shops = useShopOptions()
  const malls = useMallOptions()
  const cities = useCityOptions()

  const greeting = getGreeting(now.getHours(), t)
  const today = formatWeekdayDate(now)

  const shopItems = shops.data?.items
  const premiumCount = shopItems?.filter((shop) => shop.is_premium).length
  const inMallCount = shopItems?.filter((shop) => shop.locations.some((location) => location.mall !== null)).length
  const premiumPercent =
    shopItems && premiumCount !== undefined && shopItems.length > 0
      ? Math.round((premiumCount / shopItems.length) * 100)
      : 0

  return (
    <div className="mx-auto max-w-7xl space-y-6">
      <PageHeader
        title={userName ? `${greeting}, ${userName}` : greeting}
        description={t('dashboard.subtitle', { date: `${today.charAt(0).toUpperCase()}${today.slice(1)}` })}
      />

      <ModerationHero
        sellerApplications={pending.sellerApplications}
        promotions={pending.promotions}
        changeRequests={pending.changeRequests}
        isLoaded={pending.isLoaded}
      />

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatTile label={t('nav.malls')} value={malls.data?.total} icon={MallIcon} to="/malls">
          {cities.data && <p>{t('dashboard.inCities', { count: cities.data.total })}</p>}
        </StatTile>

        <StatTile label={t('nav.shops')} value={shops.data?.total} icon={ShopIcon} to="/shops">
          {shopItems && inMallCount !== undefined && (
            <p>{t('dashboard.shopsSplit', { inMall: inMallCount, byAddress: shopItems.length - inMallCount })}</p>
          )}
        </StatTile>

        <StatTile label={t('dashboard.premiumShops')} value={premiumCount} icon={StarIcon} to="/shops" premium>
          {shopItems && premiumCount !== undefined && (
            <>
              <Meter tone="gold" label={t('dashboard.premiumShare')} value={premiumCount} max={shopItems.length} />
              <p className="text-gold-800 dark:text-gold-300">{t('dashboard.premiumInfo', { percent: premiumPercent })}</p>
            </>
          )}
        </StatTile>

        <StatTile label={t('nav.users')} value={users.total} icon={UsersIcon} to="/users">
          {users.sellers !== undefined && users.admins !== undefined && (
            <p>
              {t('dashboard.sellers', { count: users.sellers })} · {t('dashboard.admins', { count: users.admins })}
            </p>
          )}
        </StatTile>
      </section>

      <div className="grid gap-6 xl:grid-cols-3">
        <div className="space-y-6 xl:col-span-2">
          <PendingPromotionsCard />
          <RecentApplicationsCard />
        </div>
        <div className="space-y-6">
          <CatalogHealthCard />
        </div>
      </div>
    </div>
  )
}
