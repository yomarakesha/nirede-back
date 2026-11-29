import { request } from '../../../lib/api'
import type { City, CityInput } from '../../../types/city'
import type { Page, PageParams } from '../../../types/common'

export function getCities(params: PageParams) {
  return request<Page<City>>('/admin/cities', { query: params })
}

export function getCity(id: number) {
  return request<City>(`/admin/cities/${id}`)
}

export function createCity(data: CityInput) {
  return request<City>('/admin/cities', { method: 'POST', body: data })
}

export function updateCity(id: number, data: CityInput) {
  return request<City>(`/admin/cities/${id}`, { method: 'PATCH', body: data })
}

export function deleteCity(id: number) {
  return request<void>(`/admin/cities/${id}`, { method: 'DELETE' })
}
