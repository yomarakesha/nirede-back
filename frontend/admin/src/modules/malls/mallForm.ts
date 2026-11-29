import { z } from 'zod'
import i18n from '../../i18n'
import { emptyToNull } from '../../lib/form'
import { message } from '../../lib/validation'
import type { Mall, MallFloor, MallInput, MallLayout } from '../../types/mall'

export type MallFormValues = {
  name_ru: string
  name_tk: string
  address_ru: string
  address_tk: string
  description_ru: string
  description_tk: string
  phone: string
  city_id: string
  layout: MallLayout
  floors_count: string
  opens_at: string
  closes_at: string
  sort_order: string
  is_active: boolean
}

const requiredText = (max: number) =>
  z.string().trim().min(1, message('validation.required')).max(max, message('validation.maxLength', { max }))

export const mallSchema = z
  .object({
    name_ru: requiredText(100),
    name_tk: requiredText(100),
    address_ru: requiredText(255),
    address_tk: requiredText(255),
    description_ru: z.string(),
    description_tk: z.string(),
    phone: z.string().trim().max(32, message('validation.maxLength', { max: 32 })),
    city_id: z.string().min(1, message('validation.chooseCity')),
    layout: z.enum(['floors', 'rows']),
    floors_count: z.string(),
    opens_at: z.string(),
    closes_at: z.string(),
    sort_order: z.string(),
    is_active: z.boolean(),
  })
  .superRefine((mall, ctx) => {
    if (mall.layout !== 'floors') return

    const floors = Number(mall.floors_count)
    if (!Number.isInteger(floors) || floors < 1 || floors > 50) {
      ctx.addIssue({ code: 'custom', path: ['floors_count'], message: i18n.t('validation.floorsCount') })
    }
  })

export const emptyMallForm: MallFormValues = {
  name_ru: '',
  name_tk: '',
  address_ru: '',
  address_tk: '',
  description_ru: '',
  description_tk: '',
  phone: '',
  city_id: '',
  layout: 'floors',
  floors_count: '1',
  opens_at: '',
  closes_at: '',
  sort_order: '0',
  is_active: true,
}

export function mallToFormValues(mall: Mall): MallFormValues {
  return {
    name_ru: mall.name_ru,
    name_tk: mall.name_tk,
    address_ru: mall.address_ru,
    address_tk: mall.address_tk,
    description_ru: mall.description_ru ?? '',
    description_tk: mall.description_tk ?? '',
    phone: mall.phone ?? '',
    city_id: String(mall.city_id),
    layout: mall.layout,
    floors_count: mall.floors_count === null ? '' : String(mall.floors_count),
    opens_at: mall.opens_at?.slice(0, 5) ?? '',
    closes_at: mall.closes_at?.slice(0, 5) ?? '',
    sort_order: String(mall.sort_order),
    is_active: mall.is_active,
  }
}

export function formValuesToMallInput(values: MallFormValues): MallInput {
  return {
    name_ru: values.name_ru.trim(),
    name_tk: values.name_tk.trim(),
    address_ru: values.address_ru.trim(),
    address_tk: values.address_tk.trim(),
    description_ru: emptyToNull(values.description_ru),
    description_tk: emptyToNull(values.description_tk),
    phone: emptyToNull(values.phone),
    city_id: Number(values.city_id),
    layout: values.layout,
    floors_count: values.layout === 'floors' ? Number(values.floors_count) : null,
    opens_at: emptyToNull(values.opens_at),
    closes_at: emptyToNull(values.closes_at),
    sort_order: Number(values.sort_order) || 0,
    is_active: values.is_active,
  }
}

export type FloorFormValues = {
  number: string
  label_ru: string
  label_tk: string
  summary_ru: string
  summary_tk: string
}

export const floorsSchema = z.array(
  z.object({
    number: z
      .string()
      .regex(/^\d+$/, message('malls.floorErrors.number'))
      .refine((value) => Number(value) <= 500, message('malls.floorErrors.number')),
    label_ru: z.string().max(100, message('malls.floorErrors.labelLength')),
    label_tk: z.string().max(100, message('malls.floorErrors.labelLength')),
    summary_ru: z
      .string()
      .trim()
      .min(1, message('malls.floorErrors.summaryRu'))
      .max(255, message('malls.floorErrors.summaryLength')),
    summary_tk: z
      .string()
      .trim()
      .min(1, message('malls.floorErrors.summaryTk'))
      .max(255, message('malls.floorErrors.summaryLength')),
  }),
)

export function floorToFormValues(floor: MallFloor): FloorFormValues {
  return {
    number: String(floor.number),
    label_ru: floor.label_ru ?? '',
    label_tk: floor.label_tk ?? '',
    summary_ru: floor.summary_ru,
    summary_tk: floor.summary_tk,
  }
}

export function formValuesToFloor(values: FloorFormValues): MallFloor {
  return {
    number: Number(values.number),
    label_ru: emptyToNull(values.label_ru),
    label_tk: emptyToNull(values.label_tk),
    summary_ru: values.summary_ru.trim(),
    summary_tk: values.summary_tk.trim(),
  }
}
