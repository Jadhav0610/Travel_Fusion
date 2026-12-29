import { apiClient, type ApiEnvelope } from '@/services/apiClient'
import type { Trip } from '@/types'

export interface TripPlanPayload {
  destination: string
  duration_days: number
  budget_inr: number
  group_size?: number
  travel_type?: string
  preferences?: string[]
  food_preference?: string
  transportation_preference?: string
  hotel_preference?: string
  origin?: string
}

export const tripService = {
  planFromStructured: (payload: TripPlanPayload) => apiClient.post<ApiEnvelope<Trip>>('/trips/plan', payload),

  planFromPrompt: (prompt: string) =>
    apiClient.post<ApiEnvelope<Trip>>('/trips/plan/from-prompt', { prompt }),

  listMine: (status?: string) => apiClient.get<ApiEnvelope<Trip[]>>('/trips', { params: { status } }),

  getById: (id: string) => apiClient.get<ApiEnvelope<Trip>>(`/trips/${id}`),

  update: (id: string, payload: { title?: string; status?: string }) =>
    apiClient.patch<ApiEnvelope<Trip>>(`/trips/${id}`, payload),

  remove: (id: string) => apiClient.delete<ApiEnvelope<null>>(`/trips/${id}`),

  // PDF export needs the Authorization header, so a plain <a href> won't carry the JWT —
  // fetch as a blob instead and let the caller trigger the download.
  exportPdf: (id: string) => apiClient.get(`/trips/${id}/export`, { responseType: 'blob' }),
}
