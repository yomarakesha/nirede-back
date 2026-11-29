import type { ReactNode } from 'react'

type FieldProps = {
  label: string
  hint?: string
  error?: string
  children: ReactNode
}

export function Field({ label, hint, error, children }: FieldProps) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-sm font-semibold text-neutral-700">{label}</span>
      {children}
      {error ? (
        <span className="mt-1.5 block text-sm font-medium text-rose-600 dark:text-rose-300">{error}</span>
      ) : (
        hint && <span className="mt-1.5 block text-xs text-neutral-500">{hint}</span>
      )}
    </label>
  )
}
