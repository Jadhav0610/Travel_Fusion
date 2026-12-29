import { apiClient, type ApiEnvelope } from '@/services/apiClient'
import type { Review } from '@/types'

export interface ReviewListResult {
  reviews: Review[]
  average_rating: number
  total_reviews: number
}

export const reviewService = {
  create: (payload: { target_type: string; target_id: string; rating: number; title?: string; comment: string; image_urls?: string[] }) =>
    apiClient.post<ApiEnvelope<Review>>('/reviews', payload),

  listForTarget: (targetType: string, targetId: string, sortBy = 'recent') =>
    apiClient.get<ApiEnvelope<ReviewListResult>>(`/reviews/${targetType}/${targetId}`, { params: { sort_by: sortBy } }),

  like: (reviewId: string) => apiClient.post<ApiEnvelope<Review>>(`/reviews/${reviewId}/like`),

  report: (reviewId: string) => apiClient.post<ApiEnvelope<Review>>(`/reviews/${reviewId}/report`),

  remove: (reviewId: string) => apiClient.delete<ApiEnvelope<null>>(`/reviews/${reviewId}`),
}
