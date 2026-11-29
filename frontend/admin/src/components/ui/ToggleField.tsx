import { useId } from 'react'
import { cn } from '../../lib/cn'

type ToggleFieldProps = {
  label: string
  description?: string
  checked: boolean
  onChange: (checked: boolean) => void
  tone?: 'surface' | 'white'
}

export function ToggleField({ label, description, checked, onChange, tone = 'surface' }: ToggleFieldProps) {
  const id = useId()

  return (
    <div
      className={cn(
        'flex items-center justify-between gap-6 rounded-2xl p-4',
        tone === 'white' ? 'bg-card' : 'bg-surface',
      )}
    >
      <div>
        <label htmlFor={id} className="cursor-pointer text-sm font-semibold text-neutral-900">
          {label}
        </label>
        {description && <p className="mt-0.5 text-sm text-neutral-500">{description}</p>}
      </div>
      <button
        id={id}
        type="button"
        role="switch"
        aria-checked={checked}
        onClick={() => onChange(!checked)}
        className={cn(
          'relative inline-flex h-7 w-[46px] shrink-0 items-center rounded-full transition-colors',
          'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600 dark:focus-visible:outline-brand-500',
          checked ? 'bg-brand-600' : 'bg-neutral-300',
        )}
      >
        <span
          className={cn(
            'size-5 rounded-full bg-white shadow-sm transition-transform duration-200',
            checked ? 'translate-x-[22px]' : 'translate-x-1',
          )}
        />
      </button>
    </div>
  )
}
