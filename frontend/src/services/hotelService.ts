import { apiClient, type ApiEnvelope, type ApiPaginatedEnvelope } from '@/services/apiClient'
import type { Hotel } from '@/types'

export interface HotelRecommendationParams {
  city?: string
  max_budget_inr?: number
  min_rating?: number
  travel_type?: string
}

export type HotelSort = 'best_rated' | 'stars' | 'name' | 'price_low' | 'price_high'

export interface HotelBrowseParams {
  state?: string
  city?: string
  q?: string
  min_rating?: number
  min_stars?: number
  max_budget_inr?: number
  travel_type?: string
  sort?: HotelSort
  page?: number
  page_size?: number
}

export interface HotelStateSummary {
  state: string
  hotels: number
}

export interface HotelCitySummary {
  state: string
  city: string
  hotels: number
  rated: number
}

export const hotelService = {
  browse: (params: HotelBrowseParams) => apiClient.get<ApiPaginatedEnvelope<Hotel>>('/hotels/browse', { params }),

  states: () => apiClient.get<ApiEnvelope<HotelStateSummary[]>>('/hotels/states'),

  cities: (state?: string) => apiClient.get<ApiEnvelope<HotelCitySummary[]>>('/hotels/cities', { params: { state } }),

  recommend: (params: HotelRecommendationParams) =>
    apiClient.get<ApiEnvelope<Hotel[]>>('/hotels/recommendations', { params }),

  listByCity: (city: string, page = 1, page_size = 20) =>
    apiClient.get(`/hotels/city/${city}`, { params: { page, page_size } }),

  getById: (id: string) => apiClient.get<ApiEnvelope<Hotel>>(`/hotels/${id}`),

  demandInsights: () => apiClient.get<ApiEnvelope<Record<string, unknown>>>('/hotels/demand-insights'),
}
