import { apiClient, type ApiEnvelope } from '@/services/apiClient'

export interface RouteRequest {
  origin_lat: number
  origin_lon: number
  destination_lat: number
  destination_lon: number
  profile?: 'driving-car' | 'foot-walking' | 'cycling-regular'
}

export interface RouteResult {
  id: string
  distance_km: number
  duration_minutes: number
  polyline: string
  steps: Array<{ instruction: string; distance_m: number; duration_s: number }>
}

export interface NearbyPOI {
  name: string
  latitude: number
  longitude: number
  category: string
  address: string | null
}

export const navigationService = {
  getRoute: (payload: RouteRequest) => apiClient.post<ApiEnvelope<RouteResult>>('/navigation/route', payload),

  findNearby: (payload: { latitude: number; longitude: number; category: string; radius_meters?: number }) =>
    apiClient.post<ApiEnvelope<NearbyPOI[]>>('/navigation/nearby', payload),
}
