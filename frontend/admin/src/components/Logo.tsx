import { cn } from '../lib/cn'
import { PinIcon } from './icons'

type LogoProps = {
  tone?: 'dark' | 'light'
  subtitle?: string
}

export function Logo({ tone = 'dark', subtitle }: LogoProps) {
  const light = tone === 'light'

  return (
    <div className="flex items-center gap-2.5">
      <span
        className={cn(
          'inline-flex h-9 items-center gap-1.5 rounded-full pr-4 pl-2.5 text-[15px] font-bold tracking-tight',
          light ? 'bg-white/15 text-white' : 'bg-brand-600 text-white',
        )}
      >
        <PinIcon className="size-[18px]" />
        Nirede
      </span>
      {subtitle && (
        <span className={cn('text-sm font-medium', light ? 'text-white/80' : 'text-neutral-500')}>
          {subtitle}
        </span>
      )}
    </div>
  )
}
