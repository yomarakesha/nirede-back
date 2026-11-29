import { cn } from '../../lib/cn'

export type DropdownTone = 'white' | 'surface'

export const dropdownPanelStyles =
  'z-50 max-h-72 overflow-y-auto rounded-2xl bg-card p-1.5 shadow-xl shadow-black/10 ring-1 ring-neutral-900/5 dark:shadow-black/40 transition duration-150 starting:scale-95 starting:opacity-0'

export function dropdownTriggerStyles(tone: DropdownTone, isOpen: boolean) {
  if (isOpen) return 'bg-card ring-2 ring-brand-600 dark:ring-brand-500'
  if (tone === 'surface') return 'bg-surface hover:bg-surface-strong'
  return 'bg-card ring-1 ring-neutral-200 hover:ring-neutral-300'
}

export function dropdownOptionStyles(isActive: boolean, isSelected: boolean) {
  return cn(
    'flex cursor-pointer items-center justify-between gap-3 rounded-xl px-3 py-2.5 text-sm',
    isActive && 'bg-surface',
    isSelected ? 'font-semibold text-brand-700 dark:text-brand-300' : 'text-neutral-700',
  )
}
