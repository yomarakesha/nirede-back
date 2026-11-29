import { request } from '../../../lib/api'
import type { ChangeEntityType, ChangeRequest } from '../../../types/changeRequest'
import type { Page, PageParams } from '../../../types/common'
import type { ModerationStatus } from '../../../types/models'

export function getChangeRequests(
  params: PageParams & { status?: ModerationStatus; entity_type?: ChangeEntityType },
) {
  return request<Page<ChangeRequest>>('/admin/change-requests', { query: params })
}

export function approveChangeRequest(id: number) {
  return request<ChangeRequest>(`/admin/change-requests/${id}/approve`, { method: 'POST' })
}

export function rejectChangeRequest(id: number, comment: string) {
  return request<ChangeRequest>(`/admin/change-requests/${id}/reject`, { method: 'POST', body: { comment } })
}
