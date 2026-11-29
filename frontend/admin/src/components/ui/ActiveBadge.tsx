import { useTranslation } from 'react-i18next'
import { cn } from '../../lib/cn'

export function ActiveBadge({ active }: { active: boolean }) {
  const { t } = useTranslation()

  return (
    <span
      className={cn(
        'inline-flex rounded-full px-2.5 py-1 text-xs font-semibold whitespace-nowrap',
        active ? 'bg-brand-100 text-brand-700 dark:text-brand-300' : 'bg-neutral-200 text-neutral-600',
      )}
    >
      {active ? t('common.active') : t('common.hidden')}
    </span>
  )
}
