import { cn } from '../../lib/cn'

export type ButtonVariant = 'primary' | 'secondary' | 'white' | 'glass' | 'danger' | 'destructive'
export type ButtonSize = 'sm' | 'md' | 'lg'

const variants: Record<ButtonVariant, string> = {
  primary: 'bg-brand-600 text-white hover:bg-brand-700 active:bg-brand-800',
  secondary: 'bg-surface text-neutral-900 hover:bg-surface-strong active:bg-neutral-200',
  white: 'bg-card text-brand-700 dark:text-brand-300 hover:bg-brand-50 active:bg-brand-100',
  glass: 'bg-white/15 text-white hover:bg-white/25 active:bg-white/30',
  danger: 'bg-rose-50 text-rose-700 dark:text-rose-300 hover:bg-rose-100 active:bg-rose-200 dark:active:bg-rose-100',
  destructive: 'bg-rose-600 text-white hover:bg-rose-700 active:bg-rose-800',
}

const sizes: Record<ButtonSize, string> = {
  sm: 'h-9 px-4 text-sm',
  md: 'h-11 px-5 text-sm',
  lg: 'h-[54px] px-6 text-base',
}

export function buttonStyles({ variant = 'primary', size = 'md' }: { variant?: ButtonVariant; size?: ButtonSize } = {}) {
  return cn(
    'inline-flex shrink-0 items-center justify-center gap-2 rounded-2xl font-semibold transition-colors',
    'focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand-600 dark:focus-visible:outline-brand-500',
    'disabled:pointer-events-none',
    variants[variant],
    sizes[size],
  )
}
