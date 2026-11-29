export class NotAdminError extends Error {
  constructor() {
    super('not_admin')
    this.name = 'NotAdminError'
  }
}

export type LoginErrorKind = 'wrong-code' | 'not-admin' | 'offline' | 'unknown'

export function getLoginErrorKind(error: Error): LoginErrorKind {
  if (error instanceof NotAdminError) return 'not-admin'
  if (error instanceof TypeError) return 'offline'
  if (error.message === 'otp_invalid') return 'wrong-code'
  return 'unknown'
}
