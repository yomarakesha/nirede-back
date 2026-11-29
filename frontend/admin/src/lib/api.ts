import i18n from '../i18n'
import { useAuthStore } from '../stores/auth'
import type { Tokens } from '../types/auth'

const BASE_URL = import.meta.env.VITE_API_URL

type RequestOptions = {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  query?: Record<string, string | number | undefined>
}

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function getErrorMessage(response: Response) {
  const data = await response.json().catch(() => null)
  const detail = data?.detail

  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((item) => `${item.loc.at(-1)}: ${item.msg}`).join(', ')
  }
  return i18n.t('apiErrors.status', { status: response.status })
}

function send(path: string, options: RequestOptions) {
  const url = new URL(BASE_URL + path, window.location.origin)
  for (const [key, value] of Object.entries(options.query ?? {})) {
    if (value !== undefined && value !== '') url.searchParams.set(key, String(value))
  }

  const headers: Record<string, string> = {}
  const token = useAuthStore.getState().accessToken
  if (token) headers.Authorization = `Bearer ${token}`

  let body: BodyInit | undefined
  if (options.body instanceof FormData) {
    body = options.body
  } else if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json'
    body = JSON.stringify(options.body)
  }

  return fetch(url, { method: options.method ?? 'GET', headers, body })
}

let refreshing: Promise<boolean> | null = null

function refreshTokens() {
  refreshing ??= requestNewTokens().finally(() => {
    refreshing = null
  })
  return refreshing
}

async function requestNewTokens() {
  const { refreshToken, setTokens, clear } = useAuthStore.getState()
  if (!refreshToken) return false

  const response = await fetch(BASE_URL + '/auth/refresh', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: refreshToken }),
  })

  if (!response.ok) {
    clear()
    return false
  }

  setTokens((await response.json()) as Tokens)
  return true
}

export async function request<T>(path: string, options: RequestOptions = {}) {
  let response = await send(path, options)

  const canRefresh = !path.startsWith('/auth/') && useAuthStore.getState().refreshToken
  if (response.status === 401 && canRefresh && (await refreshTokens())) {
    response = await send(path, options)
  }

  if (!response.ok) throw new ApiError(response.status, await getErrorMessage(response))
  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}
