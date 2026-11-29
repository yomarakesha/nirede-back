import { request } from '../../../lib/api'
import type { Page, PageParams } from '../../../types/common'
import type { Mall, MallDetails, MallFloor, MallInput } from '../../../types/mall'

export function getMalls(params: PageParams) {
  return request<Page<Mall>>('/admin/malls', { query: params })
}

export function getMall(id: number) {
  return request<Mall>(`/admin/malls/${id}`)
}

export function createMall(data: MallInput) {
  return request<Mall>('/admin/malls', { method: 'POST', body: data })
}

export function updateMall(id: number, data: MallInput) {
  return request<Mall>(`/admin/malls/${id}`, { method: 'PATCH', body: data })
}

export function deleteMall(id: number) {
  return request<void>(`/admin/malls/${id}`, { method: 'DELETE' })
}

export function getMallDetails(id: number) {
  return request<MallDetails>(`/malls/${id}`)
}

export function replaceMallPhotos(id: number, paths: string[]) {
  return request<MallDetails>(`/admin/malls/${id}/photos`, { method: 'PUT', body: { paths } })
}

export function replaceMallFloors(id: number, floors: MallFloor[]) {
  return request<MallDetails>(`/admin/malls/${id}/floors`, { method: 'PUT', body: floors })
}
