export type UserRole = 'user' | 'seller' | 'admin'

export type User = {
  id: number
  phone: string
  name: string | null
  role: UserRole
}

export type AuthResult = {
  access_token: string
  refresh_token: string
  user: User
}

export type Tokens = {
  access_token: string
  refresh_token: string
}
