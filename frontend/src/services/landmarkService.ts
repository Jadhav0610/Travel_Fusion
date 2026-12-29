import { apiClient, type ApiEnvelope, type ApiPaginatedEnvelope } from '@/services/apiClient'
import type { Landmark, LandmarkSummary } from '@/types'

export const landmarkService = {
  list: (params?: { state?: string; page?: number; page_size?: number }) =>
    apiClient.get<ApiPaginatedEnvelope<LandmarkSummary>>('/landmarks', { params }),

  search: (q: string) => apiClient.get<ApiEnvelope<LandmarkSummary[]>>('/landmarks/search', { params: { q } }),

  getById: (id: string) => apiClient.get<ApiEnvelope<Landmark>>(`/landmarks/${id}`),

  getByClassLabel: (classLabel: string) => apiClient.get<ApiEnvelope<Landmark>>(`/landmarks/by-class/${classLabel}`),
}
