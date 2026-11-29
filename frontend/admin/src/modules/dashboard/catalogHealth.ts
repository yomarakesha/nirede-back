import type { TranslationKey } from '../../i18n'
import type { Category } from '../../types/category'
import type { Mall } from '../../types/mall'
import type { ShopListItem } from '../../types/shop'

export type HealthItem = {
  id: number
  name: string
  to: string
}

export type HealthRow = {
  label: TranslationKey
  filled: number
  total: number
  missing: HealthItem[]
}

function buildRow<T>(
  label: TranslationKey,
  items: T[],
  isFilled: (item: T) => boolean,
  toItem: (item: T) => HealthItem,
): HealthRow {
  const missing = items.filter((item) => !isFilled(item))
  return {
    label,
    filled: items.length - missing.length,
    total: items.length,
    missing: missing.map(toItem),
  }
}

export function getCatalogHealth(shops: ShopListItem[], malls: Mall[], categories: Category[]): HealthRow[] {
  const shopItem = (shop: ShopListItem) => ({ id: shop.id, name: shop.name, to: `/shops/${shop.id}` })
  const mallItem = (mall: Mall) => ({ id: mall.id, name: mall.name_ru, to: `/malls/${mall.id}` })
  const categoryItem = (category: Category) => ({
    id: category.id,
    name: category.name_ru,
    to: `/categories/${category.id}`,
  })

  const rows = [
    buildRow('dashboard.health.shopLogos', shops, (shop) => shop.logo_url !== null, shopItem),
    buildRow('dashboard.health.shopCategories', shops, (shop) => shop.categories.length > 0, shopItem),
    buildRow('dashboard.health.mallHours', malls, (mall) => mall.opens_at !== null && mall.closes_at !== null, mallItem),
    buildRow('dashboard.health.mallDescriptions', malls, (mall) => Boolean(mall.description_ru), mallItem),
    buildRow('dashboard.health.categoryIcons', categories, (category) => category.icon_url !== null, categoryItem),
  ]

  return rows.filter((row) => row.total > 0)
}
