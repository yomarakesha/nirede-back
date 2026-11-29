import type { ComponentType, ReactNode } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router'
import { cn } from '../../lib/cn'
import { EditIcon, TrashIcon, type IconProps } from '../icons'
import { ErrorMessage } from './ErrorMessage'

type TableCardProps = {
  toolbar?: ReactNode
  footer?: ReactNode
  children: ReactNode
}

export function TableCard({ toolbar, footer, children }: TableCardProps) {
  return (
    <div className="overflow-hidden rounded-3xl bg-card shadow-sm ring-1 shadow-black/5 ring-neutral-200/70">
      {toolbar && (
        <div className="flex flex-wrap items-center gap-3 border-b border-neutral-200/70 px-4 py-4 sm:px-6">{toolbar}</div>
      )}
      {children}
      {footer}
    </div>
  )
}

export function TableSkeleton({ rows = 5 }: { rows?: number }) {
  const { t } = useTranslation()

  return (
    <div className="divide-y divide-neutral-100" aria-label={t('common.loadingLabel')}>
      {Array.from({ length: rows }, (_, index) => (
        <div key={index} className="flex items-center gap-4 px-6 py-4">
          <span className="size-10 shrink-0 rounded-xl bg-surface motion-safe:animate-pulse" />
          <div className="flex-1 space-y-2">
            <span className="block h-3 w-1/3 rounded-full bg-surface motion-safe:animate-pulse" />
            <span className="block h-2.5 w-1/5 rounded-full bg-surface motion-safe:animate-pulse" />
          </div>
          <span className="hidden h-6 w-20 rounded-full bg-surface motion-safe:animate-pulse sm:block" />
        </div>
      ))}
    </div>
  )
}

type TableEmptyProps = {
  icon: ComponentType<IconProps>
  title: string
  description?: string
  action?: ReactNode
}

export function TableEmpty({ icon: Icon, title, description, action }: TableEmptyProps) {
  return (
    <div className="flex flex-col items-center px-6 py-16 text-center">
      <span className="flex size-14 items-center justify-center rounded-2xl bg-brand-50 text-brand-600 dark:text-brand-300">
        <Icon className="size-6" />
      </span>
      <p className="mt-4 font-bold text-neutral-900">{title}</p>
      {description && <p className="mt-1 max-w-sm text-sm text-neutral-500">{description}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  )
}

export function TableError({ error }: { error: Error }) {
  return (
    <div className="p-6">
      <ErrorMessage error={error} />
    </div>
  )
}

export function CellIcon({ icon: Icon }: { icon: ComponentType<IconProps> }) {
  return (
    <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-brand-50 text-brand-600 dark:text-brand-300">
      <Icon className="size-5" />
    </span>
  )
}

type PrimaryCellProps = {
  to: string
  title: string
  subtitle?: string
  leading?: ReactNode
  badge?: ReactNode
}

export function PrimaryCell({ to, title, subtitle, leading, badge }: PrimaryCellProps) {
  return (
    <div className="flex items-center gap-3">
      {leading}
      <div className="min-w-0">
        <div className="flex items-center gap-2">
          <Link to={to} className="truncate font-semibold text-neutral-900 transition hover:text-brand-700 dark:hover:text-brand-300">
            {title}
          </Link>
          {badge}
        </div>
        {subtitle && <p className="truncate text-xs text-neutral-500">{subtitle}</p>}
      </div>
    </div>
  )
}

const actionTones = {
  neutral: 'text-neutral-500 hover:bg-surface hover:text-neutral-900',
  success: 'text-neutral-500 hover:bg-brand-50 hover:text-brand-700 dark:hover:text-brand-300',
  danger: 'text-neutral-500 hover:bg-rose-50 hover:text-rose-600 dark:hover:text-rose-300',
}

const actionBase =
  'flex size-9 items-center justify-center rounded-xl transition disabled:pointer-events-none disabled:opacity-40'

type RowActionButtonProps = {
  label: string
  icon: ComponentType<IconProps>
  onClick: () => void
  tone?: keyof typeof actionTones
  disabled?: boolean
}

export function RowActionButton({ label, icon: Icon, onClick, tone = 'neutral', disabled }: RowActionButtonProps) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={disabled}
      aria-label={label}
      title={label}
      className={cn(actionBase, actionTones[tone])}
    >
      <Icon className="size-[18px]" />
    </button>
  )
}

type RowActionsProps = {
  editTo?: string
  onDelete?: () => void
  disabled?: boolean
  children?: ReactNode
}

export function RowActions({ editTo, onDelete, disabled, children }: RowActionsProps) {
  const { t } = useTranslation()

  return (
    <div className="flex items-center justify-end gap-1">
      {children}
      {editTo && (
        <Link to={editTo} aria-label={t('common.edit')} title={t('common.edit')} className={cn(actionBase, actionTones.neutral)}>
          <EditIcon className="size-[18px]" />
        </Link>
      )}
      {onDelete && (
        <RowActionButton label={t('common.delete')} icon={TrashIcon} tone="danger" onClick={onDelete} disabled={disabled} />
      )}
    </div>
  )
}
