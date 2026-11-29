import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import i18n from '../../../i18n'
import { getOffset, PAGE_SIZE } from '../../../lib/pagination'
import { showToast } from '../../../stores/toast'
import type { ModerationStatus } from '../../../types/models'
import type { ApproveApplicationInput } from '../../../types/sellerApplication'
import {
  approveSellerApplication,
  getSellerApplications,
  rejectSellerApplication,
} from '../api/sellerApplicationsApi'

export function useSellerApplications(page: number, status: ModerationStatus | undefined) {
  return useQuery({
    queryKey: ['sellerApplications', 'list', page, status],
    queryFn: () => getSellerApplications({ limit: PAGE_SIZE, offset: getOffset(page), status }),
    placeholderData: keepPreviousData,
  })
}

export function useApproveSellerApplication() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, data }: { id: number; data: ApproveApplicationInput }) => approveSellerApplication(id, data),
    onSuccess: () => {
      showToast(i18n.t('sellerApplications.toast.approved'))
      queryClient.invalidateQueries({ queryKey: ['shops'] })
      return queryClient.invalidateQueries({ queryKey: ['sellerApplications'] })
    },
  })
}

export function useRejectSellerApplication() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, comment }: { id: number; comment: string }) => rejectSellerApplication(id, comment),
    onSuccess: () => {
      showToast(i18n.t('sellerApplications.toast.rejected'))
      return queryClient.invalidateQueries({ queryKey: ['sellerApplications'] })
    },
  })
}
