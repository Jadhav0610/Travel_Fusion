import { apiClient, type ApiEnvelope } from '@/services/apiClient'
import type { WeatherData } from '@/types'

export const weatherService = {
  get: (params: { city?: string; latitude?: number; longitude?: number }) =>
    apiClient.get<ApiEnvelope<WeatherData>>('/weather', { params }),
}
