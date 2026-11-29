import i18n, { getLanguage } from '../i18n'

const monthKeys = [
  'january',
  'february',
  'march',
  'april',
  'may',
  'june',
  'july',
  'august',
  'september',
  'october',
  'november',
  'december',
] as const

const weekdayKeys = ['sunday', 'monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday'] as const

const numberLocales = { ru: 'ru-RU', tk: 'ru-RU', en: 'en-GB' }

export function formatDate(iso: string) {
  const date = new Date(iso)
  return i18n.t('format.date', {
    day: date.getDate(),
    month: i18n.t(`format.months.${monthKeys[date.getMonth()]}`),
  })
}

export function formatWeekdayDate(date: Date) {
  return i18n.t('format.weekdayDate', {
    weekday: i18n.t(`format.weekdays.${weekdayKeys[date.getDay()]}`),
    day: date.getDate(),
    month: i18n.t(`format.months.${monthKeys[date.getMonth()]}`),
  })
}

export function formatNumber(value: number) {
  return value.toLocaleString(numberLocales[getLanguage()])
}

export type PlaceLocation = {
  mall: string | null
  floor?: number | null
  row?: string | null
  number?: string | null
}

export function formatLocation({ mall, floor, row, number }: PlaceLocation) {
  const parts: string[] = []
  if (mall) parts.push(mall)
  if (row) {
    parts.push(i18n.t('format.row', { row }))
    if (number) parts.push(i18n.t('format.place', { number }))
  } else {
    if (floor != null) parts.push(i18n.t('format.floor', { floor }))
    if (number) parts.push(i18n.t('format.number', { number }))
  }
  return parts.join(' · ')
}

export function initials(name: string) {
  const words = name.trim().split(/\s+/)
  const letters = words.length > 1 ? words[0][0] + words[1][0] : name.slice(0, 2)
  return letters.toUpperCase()
}
