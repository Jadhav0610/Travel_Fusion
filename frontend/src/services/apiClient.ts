import axios, { AxiosError, AxiosHeaders, type InternalAxiosRequestConfig } from 'axios'
import { env } from '@/config/env'
import { STORAGE_KEYS } from '@/constants/storageKeys'

export const apiClient = axios.create({
  baseURL: env.apiBaseUrl,
  headers: { 'Content-Type': 'application/json' },
})

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem(STORAGE_KEYS.ACCESS_TOKEN)
  if (token) {
    config.headers = AxiosHeaders.from(config.headers)
    config.headers.set('Authorization', `Bearer ${token}`)
  }
  return config
})

let refreshPromise: Promise<string | null> | null = null

async function refreshAccessToken(): Promise<string | null> {
  const refreshToken = localStorage.getItem(STORAGE_KEYS.REFRESH_TOKEN)
  if (!refreshToken) return null

  try {
    const normalizedBaseUrl = env.apiBaseUrl.replace(/\/+$/, '')
    const response = await axios.post(`${normalizedBaseUrl}/auth/refresh`, { refresh_token: refreshToken })
    const newAccessToken: string = response.data.data.access_token
    localStorage.setItem(STORAGE_KEYS.ACCESS_TOKEN, newAccessToken)
    return newAccessToken
  } catch {
    localStorage.removeItem(STORAGE_KEYS.ACCESS_TOKEN)
    localStorage.removeItem(STORAGE_KEYS.REFRESH_TOKEN)
    return null
  }
}

// Only exclude auth endpoints where a refresh attempt causes a loop or is meaningless
const AUTH_ENDPOINTS_EXCLUDED_FROM_REFRESH = [
  '/auth/login',
  '/auth/refresh',
  '/auth/register',
  '/auth/verify-otp',
  '/auth/resend-otp',
  '/auth/forgot-password',
  '/auth/reset-password',
]

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined

    const isExemptEndpoint = Boolean(
      originalRequest?.url &&
      AUTH_ENDPOINTS_EXCLUDED_FROM_REFRESH.some((endpoint) => originalRequest.url?.includes(endpoint))
    )

    if (error.response?.status === 401 && originalRequest && !originalRequest._retry && !isExemptEndpoint) {
      originalRequest._retry = true

      if (!refreshPromise) {
        refreshPromise = refreshAccessToken().finally(() => {
          refreshPromise = null
        })
      }
      const newToken = await refreshPromise

      if (newToken) {
        originalRequest.headers = AxiosHeaders.from(originalRequest.headers)
        originalRequest.headers.set('Authorization', `Bearer ${newToken}`)
        return apiClient(originalRequest)
      }

      // Avoid infinite reload loops if already on login or register pages
      if (typeof window !== 'undefined' && window.location.pathname !== '/login' && window.location.pathname !== '/register') {
        window.location.href = '/login'
      }
    }

    return Promise.reject(error)
  }
)

export interface ApiEnvelope<T> {
  success: boolean
  message: string
  data: T
}

export interface ApiPaginatedEnvelope<T> {
  success: boolean
  message: string
  data: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export function extractErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as {
      message?: string
      detail?: string | Array<{ msg?: string; message?: string }>
    } | undefined

    if (data?.message) return data.message
    if (typeof data?.detail === 'string') return data.detail
    if (Array.isArray(data?.detail) && data.detail.length > 0) {
      const first = data.detail[0]
      return first.msg || first.message || 'Validation failed'
    }
    if (error.message) return error.message
  }
  return 'Something went wrong. Please try again.'
}