import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import { cn } from '../../lib/cn'
import { Button } from './Button'
import { buttonStyles } from './buttonStyles'
import { ErrorMessage } from './ErrorMessage'

export function FormCard({ children }: { children: ReactNode }) {
  return <div className="rounded-3xl bg-card px-6 shadow-sm ring-1 shadow-black/5 ring-neutral-200/70 sm:px-8">{children}</div>
}

type FormSectionProps = {
  title: string
  description?: string
  children: ReactNode
}

export function FormSection({ title, description, children }: FormSectionProps) {
  return (
    <section className="grid gap-6 border-t border-neutral-200/70 py-8 first:border-t-0 lg:grid-cols-[minmax(0,1fr)_minmax(0,2fr)] lg:gap-10">
      <div>
        <h2 className="text-base font-bold text-neutral-900">{title}</h2>
        {description && <p className="mt-1 text-sm leading-relaxed text-neutral-500">{description}</p>}
      </div>
      <div className="min-w-0 space-y-5">{children}</div>
    </section>
  )
}

type FormActionsProps = {
  cancelTo: string
  submitLabel: string
  isSaving: boolean
  hasChanges: boolean
  error?: Error | null
}

export function FormActions({ cancelTo, submitLabel, isSaving, hasChanges, error }: FormActionsProps) {
  const { t } = useTranslation()

  return (
    <div className="sticky bottom-0 z-10 -mx-6 space-y-3 rounded-b-3xl border-t border-neutral-200/70 bg-card/95 px-6 py-4 backdrop-blur sm:-mx-8 sm:px-8">
      {error && <ErrorMessage error={error} />}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <span className="flex items-center gap-2 text-sm text-neutral-500">
          <span className={cn('size-2 rounded-full', hasChanges ? 'bg-gold-400' : 'bg-neutral-300')} />
          {hasChanges ? t('common.unsavedChanges') : t('common.noChanges')}
        </span>
        <div className="flex gap-2">
          <Link to={cancelTo} className={buttonStyles({ variant: 'secondary' })}>
            {t('common.cancel')}
          </Link>
          <Button type="submit" loading={isSaving}>
            {submitLabel}
          </Button>
        </div>
      </div>
    </div>
  )
}

export function FormSkeleton() {
  const { t } = useTranslation()

  return (
    <div className="space-y-10 rounded-3xl bg-card p-8 ring-1 ring-neutral-200/70" aria-label={t('common.loadingLabel')}>
      {[0, 1, 2].map((index) => (
        <div key={index} className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
          <div className="space-y-2">
            <span className="block h-4 w-32 rounded-full bg-surface motion-safe:animate-pulse" />
            <span className="block h-3 w-48 rounded-full bg-surface motion-safe:animate-pulse" />
          </div>
          <div className="space-y-3">
            <span className="block h-11 rounded-2xl bg-surface motion-safe:animate-pulse" />
            <span className="block h-11 rounded-2xl bg-surface motion-safe:animate-pulse" />
          </div>
        </div>
      ))}
    </div>
  )
}
