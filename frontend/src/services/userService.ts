import { apiClient, type ApiEnvelope } from '@/services/apiClient'
import type { User } from '@/types'

export const userService = {
  updateProfile: (payload: { name?: string; phone_number?: string; profile_picture_url?: string; travel_preferences?: Record<string, unknown> }) =>
    apiClient.patch<ApiEnvelope<User>>('/users/me', payload),

  getHistory: () => apiClient.get<ApiEnvelope<Record<string, unknown>>>('/users/me/history'),

  deactivate: () => apiClient.delete<ApiEnvelope<null>>('/users/me'),
}
