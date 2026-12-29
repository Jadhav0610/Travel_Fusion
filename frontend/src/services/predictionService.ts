import { apiClient, type ApiEnvelope, type ApiPaginatedEnvelope } from '@/services/apiClient'
import type { PredictionResult, PredictionSummary } from '@/types'

export const predictionService = {
  recognize: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return apiClient.post<ApiEnvelope<PredictionResult>>('/predictions/recognize', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },

  history: (params?: { page?: number; page_size?: number }) =>
    apiClient.get<ApiPaginatedEnvelope<PredictionSummary>>('/predictions/history', { params }),
}
