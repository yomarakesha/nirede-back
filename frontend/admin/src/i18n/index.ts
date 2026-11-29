import i18n, { type ParseKeys } from 'i18next'
import LanguageDetector from 'i18next-browser-languagedetector'
import { initReactI18next } from 'react-i18next'
import { en } from './en'
import { ru } from './ru'
import { tk } from './tk'

export type Language = 'ru' | 'tk' | 'en'
export type TranslationKey = ParseKeys

export const languages: { value: Language; label: string }[] = [
  { value: 'tk', label: 'Türkmençe' },
  { value: 'ru', label: 'Русский' },
  { value: 'en', label: 'English' },
]

i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    resources: { ru: { translation: ru }, tk: { translation: tk }, en: { translation: en } },
    supportedLngs: ['ru', 'tk', 'en'],
    fallbackLng: 'ru',
    initAsync: false,
    interpolation: { escapeValue: false },
    detection: {
      order: ['localStorage', 'navigator'],
      lookupLocalStorage: 'nirede-admin-language',
      caches: ['localStorage'],
    },
  })

export function getLanguage() {
  return (i18n.resolvedLanguage ?? 'ru') as Language
}

function updateDocument() {
  document.documentElement.lang = getLanguage()
  document.title = i18n.t('app.title')
}

updateDocument()
i18n.on('languageChanged', updateDocument)

export default i18n
