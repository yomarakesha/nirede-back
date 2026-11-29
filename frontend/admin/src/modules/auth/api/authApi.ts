import { request } from '../../../lib/api'
import type { AuthResult } from '../../../types/auth'

export function requestOtp(phone: string) {
  return request<void>('/auth/otp/request', { method: 'POST', body: { phone } })
}

export function verifyOtp(phone: string, code: string) {
  return request<AuthResult>('/auth/otp/verify', { method: 'POST', body: { phone, code } })
}

export function logout(refreshToken: string) {
  return request<void>('/auth/logout', { method: 'POST', body: { refresh_token: refreshToken } })
}
