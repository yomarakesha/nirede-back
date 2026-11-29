import { useTranslation } from 'react-i18next'
import { StarIcon } from '../icons'

export function PremiumBadge() {
  const { t } = useTranslation()

  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-gold-400 py-0.5 pr-2 pl-1.5 text-xs font-semibold text-gold-900">
      <StarIcon className="size-3" fill="currentColor" strokeWidth={0} />
      {t('common.premium')}
    </span>
  )
}
