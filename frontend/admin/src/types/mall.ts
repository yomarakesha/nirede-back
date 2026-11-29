import type { UploadedImage } from './common'

export type MallLayout = 'floors' | 'rows'

export type Mall = {
  id: number
  name_ru: string
  name_tk: string
  layout: MallLayout
  address_ru: string
  address_tk: string
  floors_count: number | null
  opens_at: string | null
  closes_at: string | null
  description_ru: string | null
  description_tk: string | null
  city_id: number
  phone: string | null
  is_active: boolean
  sort_order: number
}

export type MallInput = Omit<Mall, 'id'>

export type MallFloor = {
  number: number
  label_ru: string | null
  label_tk: string | null
  summary_ru: string
  summary_tk: string
}

export type MallDetails = Mall & {
  photos: UploadedImage[]
  floors: MallFloor[]
}
