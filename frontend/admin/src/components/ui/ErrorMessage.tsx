import { useTranslation } from 'react-i18next'
import type { TranslationKey } from '../../i18n'
import { ApiError } from '../../lib/api'

const knownMessages: Record<string, TranslationKey> = {
  otp_invalid: 'apiErrors.otpInvalid',
  invalid_phone: 'apiErrors.invalidPhone',
  city_not_found: 'apiErrors.cityNotFound',
  mall_not_found: 'apiErrors.mallNotFound',
  category_not_found: 'apiErrors.categoryNotFound',
  shop_not_found: 'apiErrors.shopNotFound',
  promotion_not_found: 'apiErrors.promotionNotFound',
  application_not_found: 'apiErrors.applicationNotFound',
  change_request_not_found: 'apiErrors.changeRequestNotFound',
  user_not_found: 'apiErrors.userNotFound',
}

function getMessageKey(error: Error): TranslationKey | null {
  if (knownMessages[error.message]) return knownMessages[error.message]
  if (error instanceof TypeError) return 'apiErrors.offline'
  if (error instanceof ApiError && error.status === 401) return 'apiErrors.sessionExpired'
  if (error instanceof ApiError && error.status === 403) return 'apiErrors.forbidden'
  return null
}

export function ErrorMessage({ error }: { error: Error }) {
  const { t } = useTranslation()
  const messageKey = getMessageKey(error)

  return (
    <p role="alert" className="rounded-2xl bg-rose-50 px-4 py-3 text-sm font-medium text-rose-700 dark:text-rose-300">
      {messageKey ? t(messageKey) : error.message}
    </p>
  )
}
