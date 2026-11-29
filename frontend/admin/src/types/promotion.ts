import type { ModerationStatus } from './models'
import type { ShopListItem } from './shop'

export type Promotion = {
  id: number
  title_ru: string
  title_tk: string
  badge: string
  description_ru: string | null
  description_tk: string | null
  image: string | null
  image_url: string | null
  starts_at: string
  ends_at: string
  status: ModerationStatus
  admin_comment: string | null
  shop: ShopListItem
}

export type PromotionInput = {
  title_ru: string
  title_tk: string
  badge: string
  description_ru: string | null
  description_tk: string | null
  image: string | null
  starts_at: string
  ends_at: string
}
