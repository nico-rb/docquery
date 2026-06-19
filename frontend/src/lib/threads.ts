import { api } from '@/lib/api'

// Shapes del contrato de /chat (ver backend app/api/chat.py).
export interface Thread {
  id: string
  title: string | null
  created_at: string
}

export interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  created_at: string
}

export function listThreads() {
  return api.get<Thread[]>('/chat/threads')
}

export function createThread(title?: string) {
  return api.post<Thread>('/chat/threads', { title: title ?? null })
}

export function getMessages(threadId: string) {
  return api.get<Message[]>(`/chat/threads/${threadId}/messages`)
}
