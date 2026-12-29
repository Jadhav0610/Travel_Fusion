import { apiClient, type ApiEnvelope } from '@/services/apiClient'
import type { Budget } from '@/types'

export interface BudgetEstimatePayload {
  destination: string
  days: number
  travelers: number
  total_budget_inr: number
  tier?: string
  trip_id?: string
}

export const budgetService = {
  estimate: (payload: BudgetEstimatePayload) => apiClient.post<ApiEnvelope<Budget>>('/budgets/estimate', payload),

  listMine: () => apiClient.get<ApiEnvelope<Budget[]>>('/budgets'),

  getById: (id: string) => apiClient.get<ApiEnvelope<Budget>>(`/budgets/${id}`),

  remove: (id: string) => apiClient.delete<ApiEnvelope<null>>(`/budgets/${id}`),

  exportPdf: (id: string) => apiClient.get(`/budgets/${id}/export`, { responseType: 'blob' }),
}
