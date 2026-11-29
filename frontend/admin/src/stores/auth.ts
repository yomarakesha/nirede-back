import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { AuthResult, Tokens, User } from '../types/auth'

type AuthState = {
  accessToken: string | null
  refreshToken: string | null
  user: User | null
  signIn: (auth: AuthResult) => void
  setTokens: (tokens: Tokens) => void
  clear: () => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      accessToken: null,
      refreshToken: null,
      user: null,
      signIn: (auth) => set({ accessToken: auth.access_token, refreshToken: auth.refresh_token, user: auth.user }),
      setTokens: (tokens) => set({ accessToken: tokens.access_token, refreshToken: tokens.refresh_token }),
      clear: () => set({ accessToken: null, refreshToken: null, user: null }),
    }),
    { name: 'nirede-admin-auth' },
  ),
)
