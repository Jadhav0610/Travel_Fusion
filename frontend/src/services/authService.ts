import { apiClient, type ApiEnvelope } from '@/services/apiClient'
import type { User } from '@/types'

export interface RegisterPayload {
  name: string
  email: string
  password: string
  phone_number?: string
}

export interface TokenPair {
  access_token: string
  refresh_token: string
  token_type: string
}

export const authService = {
  register: (payload: RegisterPayload) => apiClient.post<ApiEnvelope<User>>('/auth/register', payload),

  verifyOtp: (email: string, otp: string) =>
    apiClient.post<ApiEnvelope<TokenPair>>('/auth/verify-otp', { email, otp }),

  resendOtp: (email: string) => apiClient.post<ApiEnvelope<null>>('/auth/resend-otp', { email }),

  login: (email: string, password: string) =>
    apiClient.post<ApiEnvelope<TokenPair>>('/auth/login', { email, password }),

  forgotPassword: (email: string) => apiClient.post<ApiEnvelope<null>>('/auth/forgot-password', { email }),

  resetPassword: (reset_token: string, new_password: string) =>
    apiClient.post<ApiEnvelope<null>>('/auth/reset-password', { reset_token, new_password }),

  changePassword: (current_password: string, new_password: string) =>
    apiClient.post<ApiEnvelope<null>>('/auth/change-password', { current_password, new_password }),

  me: () => apiClient.get<ApiEnvelope<User>>('/auth/me'),
}
