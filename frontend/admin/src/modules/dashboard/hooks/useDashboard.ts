import { useQuery } from '@tanstack/react-query'
import { getChangeRequests } from '../../changeRequests/api/changeRequestsApi'
import { getPromotions } from '../../promotions/api/promotionsApi'
import { getSellerApplications } from '../../sellerApplications/api/sellerApplicationsApi'
import { getUsers } from '../../users/api/usersApi'

const ONE_MINUTE = 60_000

export function usePendingCounts() {
  const promotions = useQuery({
    queryKey: ['promotions', 'count', 'pending'],
    queryFn: () => getPromotions({ limit: 1, offset: 0, status: 'pending' }),
    refetchInterval: ONE_MINUTE,
  })
  const sellerApplications = useQuery({
    queryKey: ['sellerApplications', 'count', 'pending'],
    queryFn: () => getSellerApplications({ limit: 1, offset: 0, status: 'pending' }),
    refetchInterval: ONE_MINUTE,
  })
  const changeRequests = useQuery({
    queryKey: ['changeRequests', 'count', 'pending'],
    queryFn: () => getChangeRequests({ limit: 1, offset: 0, status: 'pending' }),
    refetchInterval: ONE_MINUTE,
  })

  return {
    promotions: promotions.data?.total ?? 0,
    sellerApplications: sellerApplications.data?.total ?? 0,
    changeRequests: changeRequests.data?.total ?? 0,
    isLoaded: promotions.isSuccess && sellerApplications.isSuccess && changeRequests.isSuccess,
  }
}

export function useUserCounts() {
  const all = useQuery({
    queryKey: ['users', 'count', 'all'],
    queryFn: () => getUsers({ limit: 1, offset: 0 }),
  })
  const sellers = useQuery({
    queryKey: ['users', 'count', 'seller'],
    queryFn: () => getUsers({ limit: 1, offset: 0, role: 'seller' }),
  })
  const admins = useQuery({
    queryKey: ['users', 'count', 'admin'],
    queryFn: () => getUsers({ limit: 1, offset: 0, role: 'admin' }),
  })

  return {
    total: all.data?.total,
    sellers: sellers.data?.total,
    admins: admins.data?.total,
  }
}

export function useRecentApplications() {
  return useQuery({
    queryKey: ['sellerApplications', 'recent'],
    queryFn: () => getSellerApplications({ limit: 5, offset: 0 }),
  })
}

export function usePendingPromotions() {
  return useQuery({
    queryKey: ['promotions', 'dashboard', 'pending'],
    queryFn: () => getPromotions({ limit: 5, offset: 0, status: 'pending' }),
  })
}
