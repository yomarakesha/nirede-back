import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import i18n from '../../../i18n'
import { fetchAllPages, getOffset, PAGE_SIZE } from '../../../lib/pagination'
import { showToast } from '../../../stores/toast'
import type { ShopInput, SubscriptionInput } from '../../../types/shop'
import {
  createShop,
  createShopSubscription,
  deleteShop,
  getShop,
  getShops,
  getShopSubscriptions,
  updateShop,
} from '../api/shopsApi'

export function useShops(page: number, search: string) {
  return useQuery({
    queryKey: ['shops', 'list', page, search],
    queryFn: () => getShops({ limit: PAGE_SIZE, offset: getOffset(page), q: search }),
    placeholderData: keepPreviousData,
  })
}

export function useShopOptions() {
  return useQuery({
    queryKey: ['shops', 'options'],
    queryFn: () => fetchAllPages(getShops),
  })
}

export function useShop(id: number) {
  return useQuery({
    queryKey: ['shops', 'detail', id],
    queryFn: () => getShop(id),
  })
}

export function useCreateShop() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: ShopInput) => createShop(data),
    onSuccess: () => {
      showToast(i18n.t('shops.toast.created'))
      return queryClient.invalidateQueries({ queryKey: ['shops'] })
    },
  })
}

export function useUpdateShop(id: number) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: ShopInput) => updateShop(id, data),
    onSuccess: () => {
      showToast(i18n.t('shops.toast.saved'))
      return queryClient.invalidateQueries({ queryKey: ['shops'] })
    },
  })
}

export function useDeleteShop() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => deleteShop(id),
    onSuccess: () => {
      showToast(i18n.t('shops.toast.deleted'))
      return queryClient.invalidateQueries({ queryKey: ['shops'] })
    },
  })
}

export function useShopSubscriptions(shopId: number) {
  return useQuery({
    queryKey: ['shops', 'subscriptions', shopId],
    queryFn: () => getShopSubscriptions(shopId),
  })
}

export function useCreateSubscription(shopId: number) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: SubscriptionInput) => createShopSubscription(shopId, data),
    onSuccess: () => {
      showToast(i18n.t('shops.toast.premiumExtended'))
      return queryClient.invalidateQueries({ queryKey: ['shops'] })
    },
  })
}
