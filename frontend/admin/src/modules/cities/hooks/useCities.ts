import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import i18n from '../../../i18n'
import { fetchAllPages, getOffset, PAGE_SIZE } from '../../../lib/pagination'
import { showToast } from '../../../stores/toast'
import type { CityInput } from '../../../types/city'
import { createCity, deleteCity, getCities, getCity, updateCity } from '../api/citiesApi'

export function useCities(page: number) {
  return useQuery({
    queryKey: ['cities', 'list', page],
    queryFn: () => getCities({ limit: PAGE_SIZE, offset: getOffset(page) }),
    placeholderData: keepPreviousData,
  })
}

export function useCityOptions() {
  return useQuery({
    queryKey: ['cities', 'options'],
    queryFn: () => fetchAllPages(getCities),
  })
}

export function useCity(id: number) {
  return useQuery({
    queryKey: ['cities', 'detail', id],
    queryFn: () => getCity(id),
  })
}

export function useCreateCity() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: CityInput) => createCity(data),
    onSuccess: () => {
      showToast(i18n.t('cities.toast.created'))
      return queryClient.invalidateQueries({ queryKey: ['cities'] })
    },
  })
}

export function useUpdateCity(id: number) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: CityInput) => updateCity(id, data),
    onSuccess: () => {
      showToast(i18n.t('cities.toast.saved'))
      return queryClient.invalidateQueries({ queryKey: ['cities'] })
    },
  })
}

export function useDeleteCity() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => deleteCity(id),
    onSuccess: () => {
      showToast(i18n.t('cities.toast.deleted'))
      return queryClient.invalidateQueries({ queryKey: ['cities'] })
    },
  })
}
