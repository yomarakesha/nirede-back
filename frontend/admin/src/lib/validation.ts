import type { TOptions } from 'i18next'
import i18n, { type TranslationKey } from '../i18n'

export function message(key: TranslationKey, options: TOptions = {}) {
  return { error: () => i18n.t(key, options) }
}
