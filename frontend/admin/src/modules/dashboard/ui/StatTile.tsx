import type { ComponentType, ReactNode } from 'react'
import { Link } from 'react-router'
import type { IconProps } from '../../../components/icons'
import { cn } from '../../../lib/cn'
import { formatNumber } from '../../../lib/format'

type StatTileProps = {
  label: string
  value: number | undefined
  icon: ComponentType<IconProps>
  to: string
  premium?: boolean
  children?: ReactNode
}

export function StatTile({ label, value, icon: Icon, to, premium = false, children }: StatTileProps) {
  return (
    <Link
      to={to}
      className={cn(
        'group flex flex-col gap-4 rounded-3xl p-5 shadow-sm ring-1 shadow-black/5 transition hover:shadow-md',
        premium
          ? 'bg-gold-50 ring-gold-300/70 hover:ring-gold-400 dark:ring-gold-400/30 dark:hover:ring-gold-400/60'
          : 'bg-card ring-neutral-200/70 hover:ring-brand-200 dark:hover:ring-brand-500',
      )}
    >
      <div className="flex items-center justify-between">
        <span className={cn('text-sm font-medium', premium ? 'text-gold-800 dark:text-gold-300' : 'text-neutral-500')}>{label}</span>
        <span
          className={cn(
            'flex size-10 items-center justify-center rounded-xl',
            premium ? 'bg-gold-400 text-gold-900' : 'bg-brand-50 text-brand-600 dark:text-brand-300',
          )}
        >
          <Icon className="size-5" fill={premium ? 'currentColor' : 'none'} />
        </span>
      </div>

      {value === undefined ? (
        <span className="block h-9 w-24 rounded-xl bg-surface motion-safe:animate-pulse" />
      ) : (
        <p className="text-3xl font-semibold tracking-tight text-neutral-900">{formatNumber(value)}</p>
      )}

      {children && <div className="space-y-2 text-xs text-neutral-500">{children}</div>}
    </Link>
  )
}
