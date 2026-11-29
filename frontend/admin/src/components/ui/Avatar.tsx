import { cn } from '../../lib/cn'
import { initials } from '../../lib/format'

type AvatarProps = {
  name: string
  shape?: 'circle' | 'square'
  tone?: 'white' | 'brand'
}

export function Avatar({ name, shape = 'circle', tone = 'white' }: AvatarProps) {
  return (
    <span
      className={cn(
        'flex size-10 shrink-0 items-center justify-center text-xs font-bold text-brand-700 dark:text-brand-300',
        shape === 'square' ? 'rounded-xl' : 'rounded-full',
        tone === 'brand' ? 'bg-brand-50' : 'bg-card',
      )}
      aria-hidden="true"
    >
      {initials(name)}
    </span>
  )
}
