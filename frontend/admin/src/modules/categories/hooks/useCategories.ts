import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import i18n from '../../../i18n'
import { fetchAllPages } from '../../../lib/pagination'
import { showToast } from '../../../stores/toast'
import type { CategoryInput } from '../../../types/category'
import {
  createCategory,
  deleteCategory,
  getCategories,
  getCategory,
  updateCategory,
} from '../api/categoriesApi'

export function useCategoryOptions() {
  return useQuery({
    queryKey: ['categories', 'options'],
    queryFn: () => fetchAllPages(getCategories),
  })
}

export function useCategory(id: number) {
  return useQuery({
    queryKey: ['categories', 'detail', id],
    queryFn: () => getCategory(id),
  })
}

export function useCreateCategory() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: CategoryInput) => createCategory(data),
    onSuccess: () => {
      showToast(i18n.t('categories.toast.created'))
      return queryClient.invalidateQueries({ queryKey: ['categories'] })
    },
  })
}

export function useUpdateCategory(id: number) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data: CategoryInput) => updateCategory(id, data),
    onSuccess: () => {
      showToast(i18n.t('categories.toast.saved'))
      queryClient.invalidateQueries({ queryKey: ['shops'] })
      return queryClient.invalidateQueries({ queryKey: ['categories'] })
    },
  })
}

export function useDeleteCategory() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (id: number) => deleteCategory(id),
    onSuccess: () => {
      showToast(i18n.t('categories.toast.deleted'))
      queryClient.invalidateQueries({ queryKey: ['shops'] })
      return queryClient.invalidateQueries({ queryKey: ['categories'] })
    },
  })
}
