import { useTranslation } from 'react-i18next'
import { getLanguage, languages } from '../../i18n'
import { Select } from '../ui/Select'

export function LanguageSelect({ className }: { className?: string }) {
  const { t, i18n } = useTranslation()

  return (
    <Select
      ariaLabel={t('layout.language')}
      options={languages}
      value={getLanguage()}
      onChange={(language) => i18n.changeLanguage(language)}
      tone="surface"
      className={className}
    />
  )
}
