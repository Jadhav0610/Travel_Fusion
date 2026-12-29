import { apiClient, type ApiEnvelope } from '@/services/apiClient'
import type { Favorite } from '@/types'

export const favoriteService = {
  toggle: (targetType: string, targetId: string) =>
    apiClient.post<ApiEnvelope<{ is_favorited: boolean; favorite: Favorite | null }>>(
      `/favorites/${targetType}/${targetId}/toggle`
    ),

  list: (targetType?: string) => apiClient.get<ApiEnvelope<Favorite[]>>('/favorites', { params: { target_type: targetType } }),
}
