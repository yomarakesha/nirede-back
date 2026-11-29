import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import i18n from '../../../i18n'
import { getOffset, PAGE_SIZE } from '../../../lib/pagination'
import { showToast } from '../../../stores/toast'
import type { UserRole } from '../../../types/auth'
import { getUsers, setUserRole } from '../api/usersApi'

export function useUsers(page: number, role: UserRole | undefined, search: string) {
  return useQuery({
    queryKey: ['users', 'list', page, role, search],
    queryFn: () => getUsers({ limit: PAGE_SIZE, offset: getOffset(page), role, q: search }),
    placeholderData: keepPreviousData,
  })
}

export function useSetUserRole() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({ id, role }: { id: number; role: UserRole }) => setUserRole(id, role),
    onSuccess: () => {
      showToast(i18n.t('users.toast.roleChanged'))
      return queryClient.invalidateQueries({ queryKey: ['users'] })
    },
  })
}
