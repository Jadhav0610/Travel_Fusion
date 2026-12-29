import { apiClient, type ApiEnvelope } from '@/services/apiClient'
import type { Notification } from '@/types'

export interface NotificationListResult {
  notifications: Notification[]
  unread_count: number
}

export const notificationService = {
  list: (unreadOnly = false) =>
    apiClient.get<ApiEnvelope<NotificationListResult>>('/notifications', { params: { unread_only: unreadOnly } }),

  markRead: (id: string) => apiClient.post<ApiEnvelope<Notification>>(`/notifications/${id}/read`),

  markAllRead: () => apiClient.post<ApiEnvelope<null>>('/notifications/read-all'),
}
