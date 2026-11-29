import { request } from '../../../lib/api'
import type { Page, PageParams } from '../../../types/common'
import type { ModerationStatus } from '../../../types/models'
import type { ApproveApplicationInput, SellerApplication } from '../../../types/sellerApplication'

export function getSellerApplications(params: PageParams & { status?: ModerationStatus }) {
  return request<Page<SellerApplication>>('/admin/seller-applications', { query: params })
}

export function approveSellerApplication(id: number, data: ApproveApplicationInput) {
  return request<SellerApplication>(`/admin/seller-applications/${id}/approve`, { method: 'POST', body: data })
}

export function rejectSellerApplication(id: number, comment: string) {
  return request<SellerApplication>(`/admin/seller-applications/${id}/reject`, { method: 'POST', body: { comment } })
}
