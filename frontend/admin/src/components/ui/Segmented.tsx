import { cn } from '../../lib/cn'

type SegmentedOption<T extends string> = {
  value: T
  label: string
}

type SegmentedProps<T extends string> = {
  label: string
  options: SegmentedOption<T>[]
  value: T
  onChange: (value: T) => void
  className?: string
}

export function Segmented<T extends string>({ label, options, value, onChange, className }: SegmentedProps<T>) {
  return (
    <div role="radiogroup" aria-label={label} className={cn('flex h-[52px] rounded-full bg-surface p-1', className)}>
      {options.map((option) => {
        const selected = option.value === value
        return (
          <button
            key={option.value}
            type="button"
            role="radio"
            aria-checked={selected}
            onClick={() => onChange(option.value)}
            className={cn(
              'h-11 flex-1 rounded-full px-4 text-sm font-semibold transition',
              selected ? 'bg-card text-neutral-900 shadow-sm dark:bg-neutral-300' : 'text-neutral-500 hover:text-neutral-800',
            )}
          >
            {option.label}
          </button>
        )
      })}
    </div>
  )
}
