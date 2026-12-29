import { apiClient, type ApiEnvelope, type ApiPaginatedEnvelope } from '@/services/apiClient'

export const PLACE_CATEGORIES = ['hotel', 'restaurant', 'hospital', 'petrol_pump', 'attraction'] as const
export type PlaceCategory = (typeof PLACE_CATEGORIES)[number]

export type CategoryCounts = Partial<Record<PlaceCategory, number>>

export interface StateSummary {
  state: string
  total: number
  by_category: CategoryCounts
}

export interface CitySummary {
  state: string
  city: string
  total: number
  latitude: number
  longitude: number
  by_category: CategoryCounts
}

export interface Place {
  id: string
  osm_id: string
  name: string | null
  category: PlaceCategory
  subtype: string | null
  city: string
  state: string
  distance_to_city_km: number | null
  latitude: number
  longitude: number
  address: string | null
  phone: string | null
  website: string | null
  opening_hours: string | null
  cuisine: string | null
  stars: number | null
  brand: string | null
  osm_url: string
}

export interface PlaceMarker {
  id: string
  name: string | null
  category: PlaceCategory
  subtype: string | null
  latitude: number
  longitude: number
  city: string
}

export interface MarkersInBounds {
  places: PlaceMarker[]
  total_in_view: number
  truncated: boolean
}

export interface Bounds {
  south: number
  west: number
  north: number
  east: number
}

export const placeService = {
  states: () => apiClient.get<ApiEnvelope<StateSummary[]>>('/places/states'),

  cities: (params: { state?: string; q?: string; limit?: number }) =>
    apiClient.get<ApiEnvelope<CitySummary[]>>('/places/cities', { params }),

  search: (params: { state?: string; city?: string; categories?: string; q?: string; page?: number; page_size?: number }) =>
    apiClient.get<ApiPaginatedEnvelope<Place>>('/places', { params }),

  get: (id: string) => apiClient.get<ApiEnvelope<Place>>(`/places/${id}`),

  inBounds: (bounds: Bounds, categories: string) =>
    apiClient.get<ApiEnvelope<MarkersInBounds>>('/places/in-bounds', { params: { ...bounds, categories } }),
}
