import type { UploadedImage } from './common'
import type { MallLayout } from './mall'

export type ShopLocation = {
  id: number
  city_id: number
  mall: { id: number; name_ru: string; name_tk: string; layout: MallLayout } | null
  floor: number | null
  row: string | null
  number: string | null
  address_ru: string | null
  address_tk: string | null
}

export type ShopCategory = {
  id: number
  name_ru: string
  name_tk: string
  slug: string
}

export type ShopListItem = {
  id: number
  name: string
  logo_url: string | null
  tagline_ru: string | null
  tagline_tk: string | null
  locations: ShopLocation[]
  is_premium: boolean
  categories: ShopCategory[]
}

export type Shop = ShopListItem & {
  logo: string | null
  photos: UploadedImage[]
  description_ru: string | null
  description_tk: string | null
  phone: string | null
  instagram: string | null
  tiktok: string | null
  opens_at: string | null
  closes_at: string | null
  how_to_find_ru: string | null
  how_to_find_tk: string | null
  is_active: boolean
}

export type LocationInput = {
  mall_id: number | null
  city_id: number | null
  floor: number | null
  row: string | null
  number: string | null
  address_ru: string | null
  address_tk: string | null
}

export type ShopInput = {
  name: string
  logo: string | null
  photos: string[]
  tagline_ru: string | null
  tagline_tk: string | null
  description_ru: string | null
  description_tk: string | null
  phone: string | null
  instagram: string | null
  tiktok: string | null
  opens_at: string | null
  closes_at: string | null
  how_to_find_ru: string | null
  how_to_find_tk: string | null
  category_ids: number[]
  is_active: boolean
  locations: LocationInput[]
}

export type Subscription = {
  id: number
  shop_id: number
  starts_at: string
  ends_at: string
  amount: string
  note: string | null
}

export type SubscriptionInput = {
  amount: number
  days: number
  note: string | null
}
