import type { ModerationStatus } from './models'
import type { ShopInput, SubscriptionInput } from './shop'

export type SellerApplication = {
  id: number
  user_id: number
  shop_id: number | null
  shop_name: string
  mall_id: number | null
  floor: number | null
  row: string | null
  number: string | null
  city_id: number | null
  address: string | null
  contact_phone: string
  status: ModerationStatus
  admin_comment: string | null
  reviewed_at: string | null
  created_at: string
}

export type ApproveApplicationInput = {
  shop: ShopInput | null
  subscription: SubscriptionInput | null
}
