import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import i18n from '../../../i18n'
import { fetchAllPages, getOffset, PAGE_SIZE } from '../../../lib/pagination'
import { showToast } from '../../../stores/toast'
import type { MallFloor, MallInput } from '../../../types/mall'
import {
  createMall,
  deleteMall,
  getMall,
  getMallDetails,
  getMalls,
  replaceMallFloors,
  replaceMallPhotos,
  updateMall,
} from '../api/mallsApi'

export function useMalls(page: number) {
  return useQuery({
    queryKey: ['malls', 'list', page],
    queryFn: () => getMalls({ limit: PAGE_SIZE, offset: getOffset(page) }),
    placeholderData: keepPreviousData,
  })
}

export function useMallOptions() {
  return useQuery({
    queryKey: ['malls', 'options'],
    queryFn: () => fetchAllPages(getMalls),
  })
}

export function useMall(id: number) {
  return useQuery({
    queryKey: ['malls', 'detail', id],
    queryFn: () => getMall(id),
  })
}

export function useCreateMall() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: MallInput) => createMall(data),
    onSuccess: () => {
      showToast(i18n.t('malls.toast.created'))
      return queryClient.invalidateQueries({ queryKey: ['malls'] })
    },
  })
}

export function useUpdateMall(id: number) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: MallInput) => updateMall(id, data),
    onSuccess: () => {
      showToast(i18n.t('malls.toast.saved'))
      return queryClient.invalidateQueries({ queryKey: ['malls'] })
    },
  })
}

export function useDeleteMall() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => deleteMall(id),
    onSuccess: () => {
      showToast(i18n.t('malls.toast.deleted'))
      queryClient.invalidateQueries({ queryKey: ['shops'] })
      return queryClient.invalidateQueries({ queryKey: ['malls'] })
    },
  })
}

export function useMallDetails(id: number) {
  return useQuery({
    queryKey: ['malls', 'details', id],
    queryFn: () => getMallDetails(id),
  })
}

export function useReplaceMallPhotos(id: number) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (paths: string[]) => replaceMallPhotos(id, paths),
    onSuccess: () => {
      showToast(i18n.t('malls.toast.photosSaved'))
      return queryClient.invalidateQueries({ queryKey: ['malls'] })
    },
  })
}

export function useReplaceMallFloors(id: number) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (floors: MallFloor[]) => replaceMallFloors(id, floors),
    onSuccess: () => {
      showToast(i18n.t('malls.toast.floorsSaved'))
      return queryClient.invalidateQueries({ queryKey: ['malls'] })
    },
  })
}
