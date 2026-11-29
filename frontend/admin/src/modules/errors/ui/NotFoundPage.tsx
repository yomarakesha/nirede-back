import { Link, useNavigate } from 'react-router'
import { useTranslation } from 'react-i18next'
import { ArrowLeftIcon } from '../../../components/icons'
import { Button } from '../../../components/ui/Button'
import { buttonStyles } from '../../../components/ui/buttonStyles'
import type { TranslationKey } from '../../../i18n'
import { MallMapIllustration } from './MallMapIllustration'

const shortcuts: { label: TranslationKey; to: string }[] = [
  { label: 'nav.shops', to: '/shops' },
  { label: 'nav.malls', to: '/malls' },
  { label: 'nav.promotions', to: '/promotions' },
  { label: 'nav.sellerApplications', to: '/seller-applications' },
]

export function NotFoundPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()

  return (
    <div className="flex min-h-[65svh] items-center justify-center">
      <div className="grid w-full max-w-5xl items-center gap-10 lg:grid-cols-2">
        <MallMapIllustration />

        <div>
          <span className="inline-flex rounded-full bg-brand-50 px-3 py-1 text-xs font-semibold text-brand-700 dark:text-brand-300">
            {t('errors.notFoundBadge')}
          </span>
          <h1 className="mt-4 text-3xl leading-tight font-bold tracking-tight text-neutral-900 sm:text-4xl">
            {t('errors.notFoundTitle')}
          </h1>
          <p className="mt-3 text-neutral-600">
            {t('errors.notFoundText')}
          </p>

          <div className="mt-6 flex flex-wrap gap-3">
            <Link to="/" className={buttonStyles()}>
              {t('errors.home')}
            </Link>
            <Button variant="secondary" onClick={() => navigate(-1)}>
              <ArrowLeftIcon className="size-4" />
              {t('common.back')}
            </Button>
          </div>

          <p className="mt-8 text-sm font-semibold text-neutral-700">{t('errors.maybe')}</p>
          <div className="mt-3 flex flex-wrap gap-2">
            {shortcuts.map((shortcut) => (
              <Link
                key={shortcut.to}
                to={shortcut.to}
                className="inline-flex h-10 items-center rounded-full bg-surface px-4 text-sm font-semibold text-neutral-700 transition hover:bg-brand-600 hover:text-white"
              >
                {t(shortcut.label)}
              </Link>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
