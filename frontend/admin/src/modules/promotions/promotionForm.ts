import { z } from 'zod'
import { dateInputToIso, emptyToNull, isoToDateInput } from '../../lib/form'
import { message } from '../../lib/validation'
import type { UploadedImage } from '../../types/common'
import type { Promotion, PromotionInput } from '../../types/promotion'

export type PromotionFormValues = {
  shop_id: string
  title_ru: string
  title_tk: string
  badge: string
  description_ru: string
  description_tk: string
  image: UploadedImage | null
  starts_on: string
  ends_on: string
}

export const promotionSchema = z
  .object({
    shop_id: z.string().min(1, message('validation.chooseShop')),
    title_ru: z.string().trim().min(1, message('validation.enterTitle')).max(200, message('validation.maxLength', { max: 200 })),
    title_tk: z.string().trim().min(1, message('validation.enterTitle')).max(200, message('validation.maxLength', { max: 200 })),
    badge: z.string().trim().min(1, message('validation.badgeExample')).max(16, message('validation.maxLength', { max: 16 })),
    description_ru: z.string(),
    description_tk: z.string(),
    starts_on: z.string().min(1, message('validation.chooseDate')),
    ends_on: z.string().min(1, message('validation.chooseDate')),
  })
  .refine((promotion) => promotion.ends_on >= promotion.starts_on, {
    path: ['ends_on'],
    ...message('validation.endBeforeStart'),
  })

export const emptyPromotionForm: PromotionFormValues = {
  shop_id: '',
  title_ru: '',
  title_tk: '',
  badge: '',
  description_ru: '',
  description_tk: '',
  image: null,
  starts_on: '',
  ends_on: '',
}

export function promotionToFormValues(promotion: Promotion): PromotionFormValues {
  return {
    shop_id: String(promotion.shop.id),
    title_ru: promotion.title_ru,
    title_tk: promotion.title_tk,
    badge: promotion.badge,
    description_ru: promotion.description_ru ?? '',
    description_tk: promotion.description_tk ?? '',
    image: promotion.image && promotion.image_url ? { path: promotion.image, url: promotion.image_url } : null,
    starts_on: isoToDateInput(promotion.starts_at),
    ends_on: isoToDateInput(promotion.ends_at),
  }
}

export function formValuesToPromotionInput(values: PromotionFormValues): PromotionInput {
  return {
    title_ru: values.title_ru.trim(),
    title_tk: values.title_tk.trim(),
    badge: values.badge.trim(),
    description_ru: emptyToNull(values.description_ru),
    description_tk: emptyToNull(values.description_tk),
    image: values.image?.path ?? null,
    starts_at: dateInputToIso(values.starts_on),
    ends_at: dateInputToIso(values.ends_on, true),
  }
}
