import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import i18n from '../../../i18n'
import { getOffset, PAGE_SIZE } from '../../../lib/pagination'
import { showToast } from '../../../stores/toast'
import type { ModerationStatus } from '../../../types/models'
import type { PromotionInput } from '../../../types/promotion'
import {
  approvePromotion,
  createPromotion,
  deletePromotion,
  getPromotion,
  getPromotions,
  rejectPromotion,
  updatePromotion,
} from '../api/promotionsApi'

export function usePromotions(page: number, status: ModerationStatus | undefined) {
  return useQuery({
    queryKey: ['promotions', 'list', page, status],
    queryFn: () => getPromotions({ limit: PAGE_SIZE, offset: getOffset(page), status }),
    placeholderData: keepPreviousData,
  })
}

export function usePromotion(id: number) {
  return useQuery({
    queryKey: ['promotions', 'detail', id],
    queryFn: () => getPromotion(id),
  })
}

export function useCreatePromotion() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: PromotionInput & { shop_id: number }) => createPromotion(data),
    onSuccess: () => {
      showToast(i18n.t('promotions.toast.created'))
      return queryClient.invalidateQueries({ queryKey: ['promotions'] })
    },
  })
}

export function useUpdatePromotion(id: number) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: PromotionInput) => updatePromotion(id, data),
    onSuccess: () => {
      showToast(i18n.t('promotions.toast.saved'))
      return queryClient.invalidateQueries({ queryKey: ['promotions'] })
    },
  })
}

export function useDeletePromotion() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => deletePromotion(id),
    onSuccess: () => {
      showToast(i18n.t('promotions.toast.deleted'))
      return queryClient.invalidateQueries({ queryKey: ['promotions'] })
    },
  })
}

export function useApprovePromotion() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => approvePromotion(id),
    onSuccess: () => {
      showToast(i18n.t('promotions.toast.approved'))
      return queryClient.invalidateQueries({ queryKey: ['promotions'] })
    },
  })
}

export function useRejectPromotion() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, comment }: { id: number; comment: string }) => rejectPromotion(id, comment),
    onSuccess: () => {
      showToast(i18n.t('promotions.toast.rejected'))
      return queryClient.invalidateQueries({ queryKey: ['promotions'] })
    },
  })
}
