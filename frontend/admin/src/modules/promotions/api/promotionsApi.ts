import { request } from '../../../lib/api'
import type { Page, PageParams } from '../../../types/common'
import type { ModerationStatus } from '../../../types/models'
import type { Promotion, PromotionInput } from '../../../types/promotion'

export function getPromotions(params: PageParams & { status?: ModerationStatus }) {
  return request<Page<Promotion>>('/admin/promotions', { query: params })
}

export function getPromotion(id: number) {
  return request<Promotion>(`/admin/promotions/${id}`)
}

export function createPromotion(data: PromotionInput & { shop_id: number }) {
  return request<Promotion>('/admin/promotions', { method: 'POST', body: data })
}

export function updatePromotion(id: number, data: PromotionInput) {
  return request<Promotion>(`/admin/promotions/${id}`, { method: 'PATCH', body: data })
}

export function deletePromotion(id: number) {
  return request<void>(`/admin/promotions/${id}`, { method: 'DELETE' })
}

export function approvePromotion(id: number) {
  return request<Promotion>(`/admin/promotions/${id}/approve`, { method: 'POST' })
}

export function rejectPromotion(id: number, comment: string) {
  return request<Promotion>(`/admin/promotions/${id}/reject`, { method: 'POST', body: { comment } })
}
