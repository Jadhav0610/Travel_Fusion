import { apiClient, type ApiEnvelope, type ApiPaginatedEnvelope } from '@/services/apiClient'
import type { TouristPlace } from '@/types'

export interface TourismFilters {
  state?: string
  city?: string
  category?: string
  q?: string
  page?: number
  page_size?: number
}

export interface TourismStateSummary {
  state: string
  places: number
  hidden_gems: number
}

export interface TourismCitySummary extends TourismStateSummary {
  city: string
}

export const tourismService = {
  list: (params?: TourismFilters & { sort?: 'popular' | 'name' }) =>
    apiClient.get<ApiPaginatedEnvelope<TouristPlace>>('/tourist-places', { params }),

  hiddenGems: (params?: TourismFilters) =>
    apiClient.get<ApiPaginatedEnvelope<TouristPlace>>('/tourist-places/hidden-gems', { params }),

  recommendations: (state?: string) =>
    apiClient.get<ApiEnvelope<TouristPlace[]>>('/tourist-places/recommendations', { params: { state } }),

  states: () => apiClient.get<ApiEnvelope<TourismStateSummary[]>>('/tourist-places/states'),

  cities: (state?: string) => apiClient.get<ApiEnvelope<TourismCitySummary[]>>('/tourist-places/cities', { params: { state } }),

  categoryCounts: (params: { state?: string; city?: string; hidden_gems?: boolean }) =>
    apiClient.get<ApiEnvelope<Record<string, number>>>('/tourist-places/category-counts', { params }),

  getById: (id: string) => apiClient.get<ApiEnvelope<TouristPlace>>(`/tourist-places/${id}`),
}
