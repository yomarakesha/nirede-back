import { z } from 'zod'
import i18n, { type TranslationKey } from '../../i18n'
import { emptyToNull, numberOrNull } from '../../lib/form'
import { message } from '../../lib/validation'
import type { UploadedImage } from '../../types/common'
import type { LocationInput, Shop, ShopInput, ShopLocation } from '../../types/shop'

export type LocationFormValues = {
  mall_id: string
  floor: string
  row: string
  number: string
  city_id: string
  address_ru: string
  address_tk: string
}

export type ShopFormValues = {
  name: string
  logo: UploadedImage | null
  photos: UploadedImage[]
  tagline_ru: string
  tagline_tk: string
  description_ru: string
  description_tk: string
  phone: string
  instagram: string
  tiktok: string
  opens_at: string
  closes_at: string
  how_to_find_ru: string
  how_to_find_tk: string
  category_ids: number[]
  is_active: boolean
  locations: LocationFormValues[]
}

export const emptyLocation: LocationFormValues = {
  mall_id: '',
  floor: '',
  row: '',
  number: '',
  city_id: '',
  address_ru: '',
  address_tk: '',
}

export const emptyShopForm: ShopFormValues = {
  name: '',
  logo: null,
  photos: [],
  tagline_ru: '',
  tagline_tk: '',
  description_ru: '',
  description_tk: '',
  phone: '',
  instagram: '',
  tiktok: '',
  opens_at: '',
  closes_at: '',
  how_to_find_ru: '',
  how_to_find_tk: '',
  category_ids: [],
  is_active: true,
  locations: [emptyLocation],
}

// Instagram / TikTok username; "@" is optional, the API stores it without one.
const handleSchema = z
  .string()
  .trim()
  .regex(/^@?[A-Za-z0-9._]{0,30}$/, message('validation.handleFormat'))

function handleOrNull(value: string) {
  return emptyToNull(value.trim().replace(/^@/, ''))
}

export const shopSchema = z
  .object({
    name: z.string().trim().min(1, message('validation.enterName')).max(100, message('validation.maxLength', { max: 100 })),
    phone: z.string().trim().max(32, message('validation.maxLength', { max: 32 })),
    tagline_ru: z.string().trim().max(100, message('validation.maxLength', { max: 100 })),
    tagline_tk: z.string().trim().max(100, message('validation.maxLength', { max: 100 })),
    description_ru: z.string().max(5000, message('validation.maxLength', { max: 5000 })),
    description_tk: z.string().max(5000, message('validation.maxLength', { max: 5000 })),
    instagram: handleSchema,
    tiktok: handleSchema,
    opens_at: z.string(),
    closes_at: z.string(),
    how_to_find_ru: z.string(),
    how_to_find_tk: z.string(),
    category_ids: z.array(z.number()),
    is_active: z.boolean(),
    locations: z
      .array(
        z.object({
          mall_id: z.string(),
          floor: z.string(),
          row: z.string(),
          number: z.string(),
          city_id: z.string(),
          address_ru: z.string(),
          address_tk: z.string(),
        }),
      )
      .min(1, message('validation.addLocation')),
  })
  .superRefine((shop, ctx) => {
    shop.locations.forEach((location, index) => {
      const problem = (key: TranslationKey) =>
        ctx.addIssue({
          code: 'custom',
          path: ['locations'],
          message: i18n.t('shops.locationProblem', { number: index + 1, problem: i18n.t(key) }),
        })

      if (location.mall_id) {
        if (!location.floor.trim() && !location.row.trim()) problem('shops.locationErrors.floorOrRow')
        if (!location.number.trim()) problem('shops.locationErrors.number')
      } else {
        if (!location.city_id) problem('shops.locationErrors.city')
        if (!location.address_ru.trim()) problem('shops.locationErrors.addressRu')
        if (!location.address_tk.trim()) problem('shops.locationErrors.addressTk')
      }
    })
  })

function locationToFormValues(location: ShopLocation): LocationFormValues {
  return {
    mall_id: location.mall ? String(location.mall.id) : '',
    floor: location.floor === null ? '' : String(location.floor),
    row: location.row ?? '',
    number: location.number ?? '',
    city_id: String(location.city_id),
    address_ru: location.address_ru ?? '',
    address_tk: location.address_tk ?? '',
  }
}

export function shopToFormValues(shop: Shop): ShopFormValues {
  return {
    name: shop.name,
    logo: shop.logo && shop.logo_url ? { path: shop.logo, url: shop.logo_url } : null,
    photos: shop.photos,
    tagline_ru: shop.tagline_ru ?? '',
    tagline_tk: shop.tagline_tk ?? '',
    description_ru: shop.description_ru ?? '',
    description_tk: shop.description_tk ?? '',
    phone: shop.phone ?? '',
    instagram: shop.instagram ?? '',
    tiktok: shop.tiktok ?? '',
    opens_at: shop.opens_at?.slice(0, 5) ?? '',
    closes_at: shop.closes_at?.slice(0, 5) ?? '',
    how_to_find_ru: shop.how_to_find_ru ?? '',
    how_to_find_tk: shop.how_to_find_tk ?? '',
    category_ids: shop.categories.map((category) => category.id),
    is_active: shop.is_active,
    locations: shop.locations.map(locationToFormValues),
  }
}

function formValuesToLocationInput(location: LocationFormValues): LocationInput {
  if (location.mall_id) {
    return {
      mall_id: Number(location.mall_id),
      city_id: null,
      floor: numberOrNull(location.floor),
      row: emptyToNull(location.row),
      number: emptyToNull(location.number),
      address_ru: null,
      address_tk: null,
    }
  }

  return {
    mall_id: null,
    city_id: Number(location.city_id),
    floor: null,
    row: null,
    number: null,
    address_ru: emptyToNull(location.address_ru),
    address_tk: emptyToNull(location.address_tk),
  }
}

export function formValuesToShopInput(values: ShopFormValues): ShopInput {
  return {
    name: values.name.trim(),
    logo: values.logo?.path ?? null,
    photos: values.photos.map((photo) => photo.path),
    tagline_ru: emptyToNull(values.tagline_ru),
    tagline_tk: emptyToNull(values.tagline_tk),
    description_ru: emptyToNull(values.description_ru),
    description_tk: emptyToNull(values.description_tk),
    phone: emptyToNull(values.phone),
    instagram: handleOrNull(values.instagram),
    tiktok: handleOrNull(values.tiktok),
    opens_at: emptyToNull(values.opens_at),
    closes_at: emptyToNull(values.closes_at),
    how_to_find_ru: emptyToNull(values.how_to_find_ru),
    how_to_find_tk: emptyToNull(values.how_to_find_tk),
    category_ids: values.category_ids,
    is_active: values.is_active,
    locations: values.locations.map(formValuesToLocationInput),
  }
}
