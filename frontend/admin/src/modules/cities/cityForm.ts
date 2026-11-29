import { z } from 'zod'
import { message } from '../../lib/validation'
import type { CityInput } from '../../types/city'

export const citySchema = z.object({
  name_ru: z.string().trim().min(1, message('validation.enterName')).max(100, message('validation.maxLength', { max: 100 })),
  name_tk: z.string().trim().min(1, message('validation.enterName')).max(100, message('validation.maxLength', { max: 100 })),
  is_active: z.boolean(),
})

export const emptyCity: CityInput = {
  name_ru: '',
  name_tk: '',
  is_active: true,
}
