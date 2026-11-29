import { cn } from '../../lib/cn'

type MeterProps = {
  label: string
  value: number
  max: number
  tone?: 'brand' | 'gold'
}

export function Meter({ label, value, max, tone = 'brand' }: MeterProps) {
  const percent = max > 0 ? Math.round((value / max) * 100) : 0

  return (
    <div
      role="meter"
      aria-label={label}
      aria-valuemin={0}
      aria-valuemax={max}
      aria-valuenow={value}
      className={cn('h-2 overflow-hidden rounded-full', tone === 'gold' ? 'bg-gold-100' : 'bg-brand-100')}
    >
      <div
        className={cn('h-full rounded-full transition-[width] duration-500', tone === 'gold' ? 'bg-gold-400' : 'bg-brand-600 dark:bg-brand-300')}
        style={{ width: `${percent}%` }}
      />
    </div>
  )
}
