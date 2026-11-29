import { isRouteErrorResponse, useRouteError } from 'react-router'
import { useTranslation } from 'react-i18next'
import { buttonStyles } from '../../../components/ui/buttonStyles'
import { cn } from '../../../lib/cn'
import { ClosedShopIllustration } from './ClosedShopIllustration'
import { NotFoundPage } from './NotFoundPage'

function getErrorText(error: unknown) {
  if (isRouteErrorResponse(error)) return `${error.status} ${error.statusText}`
  if (error instanceof Error) return error.stack ?? error.message
  return String(error)
}

function isNewVersionError(error: unknown) {
  return (
    error instanceof Error &&
    /dynamically imported module|importing a module script failed|error loading dynamically/i.test(error.message)
  )
}

export function ErrorPage({ fullScreen = false }: { fullScreen?: boolean }) {
  const { t } = useTranslation()
  const error = useRouteError()

  if (isRouteErrorResponse(error) && error.status === 404) return <NotFoundPage />

  const newVersion = isNewVersionError(error)

  return (
    <div className={cn('flex items-center justify-center', fullScreen ? 'min-h-svh bg-page p-4 sm:p-8' : 'min-h-[65svh]')}>
      <div className="grid w-full max-w-5xl items-center gap-10 rounded-3xl bg-surface p-6 sm:p-10 lg:grid-cols-2">
        <ClosedShopIllustration />

        <div>
          <span className="inline-flex rounded-full bg-gold-100 px-3 py-1 text-xs font-semibold text-gold-800 dark:text-gold-300">
            {newVersion ? t('errors.updateBadge') : t('errors.brokenBadge')}
          </span>
          <h1 className="mt-4 text-3xl leading-tight font-bold tracking-tight text-neutral-900 sm:text-4xl">
            {newVersion ? t('errors.updateTitle') : t('errors.brokenTitle')}
          </h1>
          <p className="mt-3 text-neutral-600">
            {newVersion
              ? t('errors.updateText')
              : t('errors.brokenText')}
          </p>

          <div className="mt-6 flex flex-wrap gap-3">
            <button type="button" onClick={() => window.location.reload()} className={buttonStyles()}>
              {t('errors.reload')}
            </button>
            {!newVersion && (
              <a href="/" className={buttonStyles({ variant: 'white' })}>
                {t('errors.home')}
              </a>
            )}
          </div>

          {!newVersion && (
            <details className="mt-6 rounded-2xl bg-card p-4 text-sm">
              <summary className="cursor-pointer font-semibold text-neutral-700">{t('errors.devDetails')}</summary>
              <pre className="mt-3 max-h-48 overflow-auto text-xs whitespace-pre-wrap text-neutral-500">
                {getErrorText(error)}
              </pre>
            </details>
          )}
        </div>
      </div>
    </div>
  )
}
