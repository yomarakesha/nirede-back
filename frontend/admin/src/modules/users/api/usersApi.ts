import { request } from '../../../lib/api'
import type { User, UserRole } from '../../../types/auth'
import type { Page, PageParams } from '../../../types/common'

export function getUsers(params: PageParams & { role?: UserRole; q?: string }) {
  return request<Page<User>>('/admin/users', { query: params })
}

export function setUserRole(id: number, role: UserRole) {
  return request<User>(`/admin/users/${id}`, { method: 'PATCH', body: { role } })
}
