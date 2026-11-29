import { useTranslation } from 'react-i18next'
import { cn } from '../../lib/cn'
import type { ModerationStatus } from '../../types/models'

const styles: Record<ModerationStatus, string> = {
  pending: 'bg-gold-100 text-gold-800 dark:text-gold-300',
  approved: 'bg-brand-100 text-brand-700 dark:text-brand-300',
  rejected: 'bg-rose-100 text-rose-700 dark:text-rose-300',
}

export function StatusBadge({ status }: { status: ModerationStatus }) {
  const { t } = useTranslation()

  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full px-2.5 py-1 text-xs font-semibold whitespace-nowrap',
        styles[status],
      )}
    >
      {t(`status.${status}`)}
    </span>
  )
}
