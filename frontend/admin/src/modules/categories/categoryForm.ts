import { z } from 'zod'
import { emptyToNull } from '../../lib/form'
import { message } from '../../lib/validation'
import type { Category, CategoryInput } from '../../types/category'
import type { UploadedImage } from '../../types/common'

export type CategoryFormValues = {
  icon: UploadedImage | null
  parent_id: string
  name_ru: string
  name_tk: string
  slug: string
  subtitle_ru: string
  subtitle_tk: string
  search_aliases_ru: string
  search_aliases_tk: string
  sort_order: string
  is_active: boolean
}

export const categorySchema = z.object({
  parent_id: z.string(),
  name_ru: z.string().trim().min(1, message('validation.enterName')).max(100, message('validation.maxLength', { max: 100 })),
  name_tk: z.string().trim().min(1, message('validation.enterName')).max(100, message('validation.maxLength', { max: 100 })),
  slug: z
    .string()
    .trim()
    .min(1, message('validation.enterSlug'))
    .max(100, message('validation.maxLength', { max: 100 }))
    .regex(/^[a-z0-9-]+$/, message('validation.slugFormat')),
  subtitle_ru: z.string().trim().max(100, message('validation.maxLength', { max: 100 })),
  subtitle_tk: z.string().trim().max(100, message('validation.maxLength', { max: 100 })),
  search_aliases_ru: z.string(),
  search_aliases_tk: z.string(),
  sort_order: z.string(),
  is_active: z.boolean(),
})

export const emptyCategoryForm: CategoryFormValues = {
  icon: null,
  parent_id: '',
  name_ru: '',
  name_tk: '',
  slug: '',
  subtitle_ru: '',
  subtitle_tk: '',
  search_aliases_ru: '',
  search_aliases_tk: '',
  sort_order: '0',
  is_active: true,
}

export function categoryToFormValues(category: Category): CategoryFormValues {
  return {
    icon: category.icon && category.icon_url ? { path: category.icon, url: category.icon_url } : null,
    parent_id: category.parent_id === null ? '' : String(category.parent_id),
    name_ru: category.name_ru,
    name_tk: category.name_tk,
    slug: category.slug,
    subtitle_ru: category.subtitle_ru ?? '',
    subtitle_tk: category.subtitle_tk ?? '',
    search_aliases_ru: category.search_aliases_ru ?? '',
    search_aliases_tk: category.search_aliases_tk ?? '',
    sort_order: String(category.sort_order),
    is_active: category.is_active,
  }
}

export function formValuesToCategoryInput(values: CategoryFormValues): CategoryInput {
  return {
    icon: values.icon?.path ?? null,
    parent_id: values.parent_id ? Number(values.parent_id) : null,
    name_ru: values.name_ru.trim(),
    name_tk: values.name_tk.trim(),
    slug: values.slug.trim(),
    subtitle_ru: emptyToNull(values.subtitle_ru),
    subtitle_tk: emptyToNull(values.subtitle_tk),
    search_aliases_ru: emptyToNull(values.search_aliases_ru),
    search_aliases_tk: emptyToNull(values.search_aliases_tk),
    sort_order: Number(values.sort_order) || 0,
    is_active: values.is_active,
  }
}
