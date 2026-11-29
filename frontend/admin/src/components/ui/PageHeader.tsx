import { Fragment, type ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import { ChevronRightIcon } from '../icons'

type Breadcrumb = {
  label: string
  to?: string
}

type PageHeaderProps = {
  title: string
  description?: string
  breadcrumbs?: Breadcrumb[]
  meta?: ReactNode
  actions?: ReactNode
}

export function PageHeader({ title, description, breadcrumbs, meta, actions }: PageHeaderProps) {
  const { t } = useTranslation()

  return (
    <div className="space-y-3">
      {breadcrumbs && (
        <nav aria-label={t('common.breadcrumbs')} className="flex flex-wrap items-center gap-1.5 text-sm text-neutral-500">
          {breadcrumbs.map((crumb, index) => (
            <Fragment key={crumb.label}>
              {index > 0 && <ChevronRightIcon className="size-3.5 text-neutral-400" />}
              {crumb.to ? (
                <Link to={crumb.to} className="font-medium transition hover:text-brand-700 dark:hover:text-brand-300">
                  {crumb.label}
                </Link>
              ) : (
                <span className="font-medium text-neutral-900">{crumb.label}</span>
              )}
            </Fragment>
          ))}
        </nav>
      )}

      <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-3xl font-bold tracking-tight text-neutral-900">{title}</h1>
            {meta}
          </div>
          {description && <p className="mt-1.5 text-neutral-500">{description}</p>}
        </div>
        {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
      </div>
    </div>
  )
}
