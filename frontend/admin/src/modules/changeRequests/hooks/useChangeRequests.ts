import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import i18n from '../../../i18n'
import { getOffset, PAGE_SIZE } from '../../../lib/pagination'
import { showToast } from '../../../stores/toast'
import type { ChangeEntityType } from '../../../types/changeRequest'
import type { ModerationStatus } from '../../../types/models'
import { approveChangeRequest, getChangeRequests, rejectChangeRequest } from '../api/changeRequestsApi'

export function useChangeRequests(
  page: number,
  status: ModerationStatus | undefined,
  entityType: ChangeEntityType | undefined,
) {
  return useQuery({
    queryKey: ['changeRequests', 'list', page, status, entityType],
    queryFn: () =>
      getChangeRequests({ limit: PAGE_SIZE, offset: getOffset(page), status, entity_type: entityType }),
    placeholderData: keepPreviousData,
  })
}

export function useApproveChangeRequest() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => approveChangeRequest(id),
    onSuccess: () => {
      showToast(i18n.t('changeRequests.toast.approved'))
      queryClient.invalidateQueries({ queryKey: ['shops'] })
      queryClient.invalidateQueries({ queryKey: ['promotions'] })
      return queryClient.invalidateQueries({ queryKey: ['changeRequests'] })
    },
  })
}

export function useRejectChangeRequest() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, comment }: { id: number; comment: string }) => rejectChangeRequest(id, comment),
    onSuccess: () => {
      showToast(i18n.t('changeRequests.toast.rejected'))
      return queryClient.invalidateQueries({ queryKey: ['changeRequests'] })
    },
  })
}
