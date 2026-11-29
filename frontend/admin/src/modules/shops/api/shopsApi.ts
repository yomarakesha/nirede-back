import { request } from '../../../lib/api'
import type { Page, PageParams } from '../../../types/common'
import type { Shop, ShopInput, ShopListItem, Subscription, SubscriptionInput } from '../../../types/shop'

export function getShops(params: PageParams & { q?: string }) {
  return request<Page<ShopListItem>>('/admin/shops', { query: params })
}

export function getShop(id: number) {
  return request<Shop>(`/admin/shops/${id}`)
}

export function createShop(data: ShopInput) {
  return request<Shop>('/admin/shops', { method: 'POST', body: data })
}

export function updateShop(id: number, data: ShopInput) {
  return request<Shop>(`/admin/shops/${id}`, { method: 'PATCH', body: data })
}

export function deleteShop(id: number) {
  return request<void>(`/admin/shops/${id}`, { method: 'DELETE' })
}

export function getShopSubscriptions(shopId: number) {
  return request<Subscription[]>(`/admin/shops/${shopId}/subscriptions`)
}

export function createShopSubscription(shopId: number, data: SubscriptionInput) {
  return request<Subscription>(`/admin/shops/${shopId}/subscriptions`, { method: 'POST', body: data })
}
