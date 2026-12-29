import { apiClient, type ApiEnvelope } from '@/services/apiClient'
import type { ChatResponse, ChatSessionSummary } from '@/types'

export const assistantService = {
  chat: (message: string, sessionId?: string) =>
    apiClient.post<ApiEnvelope<ChatResponse>>('/assistant/chat', { message, session_id: sessionId ?? null }),

  listSessions: () => apiClient.get<ApiEnvelope<ChatSessionSummary[]>>('/assistant/sessions'),
}
