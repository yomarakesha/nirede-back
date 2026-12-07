export type Category = {
  id: number
  name_ru: string
  name_tk: string
  slug: string
  icon: string | null
  icon_url: string | null
  subtitle_ru: string | null
  subtitle_tk: string | null
  parent_id: number | null
  search_aliases_ru: string | null
  search_aliases_tk: string | null
  sort_order: number
  is_active: boolean
}

export type CategoryInput = Omit<Category, 'id' | 'icon_url'>
