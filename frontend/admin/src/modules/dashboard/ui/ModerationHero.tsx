import type { ComponentType } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import {
  CheckIcon,
  ChevronRightIcon,
  ClipboardIcon,
  EditIcon,
  PercentIcon,
  type IconProps,
} from '../../../components/icons'
import { cn } from '../../../lib/cn'

type Queue = {
  label: string
  count: number
  icon: ComponentType<IconProps>
  to: string
}

type ModerationHeroProps = {
  sellerApplications: number
  promotions: number
  changeRequests: number
  isLoaded: boolean
}

export function ModerationHero({ sellerApplications, promotions, changeRequests, isLoaded }: ModerationHeroProps) {
  const { t } = useTranslation()
  const total = sellerApplications + promotions + changeRequests

  const queues: Queue[] = [
    { label: t('dashboard.hero.premiumApplications'), count: sellerApplications, icon: ClipboardIcon, to: '/seller-applications' },
    { label: t('nav.promotions'), count: promotions, icon: PercentIcon, to: '/promotions' },
    { label: t('dashboard.hero.sellerEdits'), count: changeRequests, icon: EditIcon, to: '/change-requests' },
  ]

  const summary =
    total === 0
      ? t('dashboard.hero.allChecked')
      : t('dashboard.hero.summary', {
          applications: t('dashboard.hero.applications', { count: sellerApplications }),
          promotions: t('dashboard.hero.promotions', { count: promotions }),
          edits: t('dashboard.hero.edits', { count: changeRequests }),
        })

  return (
    <section className="relative overflow-hidden rounded-3xl bg-brand-600 p-6 text-white sm:p-8">
      <div className="absolute -top-24 -right-16 size-80 rounded-full bg-white/5" />
      <div className="absolute -bottom-28 left-1/3 size-72 rounded-full bg-white/5" />

      <div className="relative grid gap-8 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.7fr)] lg:items-center">
        <div>
          <p className="text-sm font-semibold text-white/80">{t('layout.pendingReview')}</p>
          <div className="mt-1 flex items-center gap-3">
            {isLoaded ? (
              <p className="text-6xl font-semibold tracking-tight">{total}</p>
            ) : (
              <span className="block h-14 w-20 rounded-2xl bg-white/15 motion-safe:animate-pulse" />
            )}
            {isLoaded && total === 0 && (
              <span className="flex size-10 items-center justify-center rounded-full bg-white/15">
                <CheckIcon className="size-5" />
              </span>
            )}
          </div>
          <p className="mt-2 max-w-sm text-white/80">{isLoaded ? summary : t('dashboard.hero.counting')}</p>
        </div>

        <div className="grid gap-3 sm:grid-cols-3">
          {queues.map((queue) => {
            const hasItems = queue.count > 0

            return (
              <Link
                key={queue.to}
                to={queue.to}
                className={cn(
                  'group flex flex-col gap-5 rounded-2xl p-4 transition',
                  hasItems ? 'bg-card text-neutral-900 hover:bg-brand-50' : 'bg-white/10 text-white hover:bg-white/15',
                )}
              >
                <div className="flex items-center justify-between">
                  <span
                    className={cn(
                      'flex size-10 items-center justify-center rounded-xl',
                      hasItems ? 'bg-brand-50 text-brand-600 dark:text-brand-300' : 'bg-white/15 text-white',
                    )}
                  >
                    <queue.icon className="size-5" />
                  </span>
                  <ChevronRightIcon
                    className={cn(
                      'size-4 transition-transform group-hover:translate-x-0.5',
                      hasItems ? 'text-neutral-400' : 'text-white/60',
                    )}
                  />
                </div>
                <div>
                  <p className="text-3xl font-semibold tracking-tight">{queue.count}</p>
                  <p className={cn('text-sm font-medium', hasItems ? 'text-neutral-600' : 'text-white/80')}>
                    {queue.label}
                  </p>
                </div>
              </Link>
            )
          })}
        </div>
      </div>
    </section>
  )
}
