import { request } from '../../../lib/api'
import type { Category, CategoryInput } from '../../../types/category'
import type { Page, PageParams } from '../../../types/common'

export function getCategories(params: PageParams) {
  return request<Page<Category>>('/admin/categories', { query: params })
}

export function getCategory(id: number) {
  return request<Category>(`/admin/categories/${id}`)
}

export function createCategory(data: CategoryInput) {
  return request<Category>('/admin/categories', { method: 'POST', body: data })
}

export function updateCategory(id: number, data: CategoryInput) {
  return request<Category>(`/admin/categories/${id}`, { method: 'PATCH', body: data })
}

export function deleteCategory(id: number) {
  return request<void>(`/admin/categories/${id}`, { method: 'DELETE' })
}
