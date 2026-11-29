import type { ReactNode } from 'react'
import { cn } from '../../lib/cn'

type Tab<Value extends string> = {
  value: Value
  label: string
  extra?: ReactNode
}

type TabsProps<Value extends string> = {
  tabs: Tab<Value>[]
  value: Value
  onChange: (value: Value) => void
}

export function Tabs<Value extends string>({ tabs, value, onChange }: TabsProps<Value>) {
  return (
    <div role="tablist" className="flex gap-1 overflow-x-auto border-b border-neutral-200/70">
      {tabs.map((tab) => {
        const selected = tab.value === value
        return (
          <button
            key={tab.value}
            type="button"
            role="tab"
            aria-selected={selected}
            onClick={() => onChange(tab.value)}
            className={cn(
              '-mb-px flex shrink-0 items-center gap-2 border-b-2 px-4 py-3 text-sm font-semibold transition-colors',
              selected
                ? 'border-brand-600 text-brand-700 dark:border-brand-300 dark:text-brand-300'
                : 'border-transparent text-neutral-500 hover:border-neutral-300 hover:text-neutral-800',
            )}
          >
            {tab.label}
            {tab.extra}
          </button>
        )
      })}
    </div>
  )
}
