import i18n, { type TranslationKey } from '../../i18n'

const fieldLabels: Record<string, TranslationKey> = {
  name: 'form.name',
  logo: 'shops.logo',
  photos: 'form.photos',
  phone: 'form.phone',
  tagline_ru: 'shops.taglineRu',
  tagline_tk: 'shops.taglineTk',
  instagram: 'shops.instagram',
  tiktok: 'shops.tiktok',
  opens_at: 'malls.opens',
  closes_at: 'malls.closes',
  how_to_find_ru: 'changeRequests.fields.howToFindRu',
  how_to_find_tk: 'changeRequests.fields.howToFindTk',
  category_ids: 'changeRequests.fields.categoryIds',
  title_ru: 'promotions.titleRu',
  title_tk: 'promotions.titleTk',
  badge: 'promotions.badge',
  description_ru: 'promotions.descriptionRu',
  description_tk: 'promotions.descriptionTk',
  image: 'promotions.image',
  starts_at: 'promotions.start',
  ends_at: 'promotions.end',
}

export function getFieldLabel(field: string) {
  const key = fieldLabels[field]
  return key ? i18n.t(key) : field
}

export function formatValue(value: unknown) {
  if (value === null || value === undefined || value === '') return '—'
  if (typeof value === 'boolean') return value ? i18n.t('common.yes') : i18n.t('common.no')
  if (typeof value === 'string' || typeof value === 'number') return String(value)
  if (Array.isArray(value) && value.every((item) => typeof item !== 'object')) return value.join(', ')
  return JSON.stringify(value)
}
