import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useAuthStore } from '../../../stores/auth'
import { logout, requestOtp, verifyOtp } from '../api/authApi'
import { NotAdminError } from '../loginError'

export function useRequestOtp() {
  return useMutation({
    mutationFn: (phone: string) => requestOtp(phone),
  })
}

export function useVerifyOtp() {
  const signIn = useAuthStore((state) => state.signIn)

  return useMutation({
    mutationFn: async ({ phone, code }: { phone: string; code: string }) => {
      const auth = await verifyOtp(phone, code)
      if (auth.user.role !== 'admin') {
        await logout(auth.refresh_token).catch(() => undefined)
        throw new NotAdminError()
      }
      return auth
    },
    onSuccess: (auth) => signIn(auth),
  })
}

export function useLogout() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async () => {
      const refreshToken = useAuthStore.getState().refreshToken
      if (refreshToken) await logout(refreshToken).catch(() => undefined)
    },
    onSettled: () => {
      useAuthStore.getState().clear()
      queryClient.clear()
    },
  })
}
