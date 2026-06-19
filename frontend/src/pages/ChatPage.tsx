import { useChat } from '@ai-sdk/react'
import { DefaultChatTransport, type UIMessage } from 'ai'
import type { FormEvent } from 'react'
import { useEffect, useMemo, useState } from 'react'
import { useParams } from 'react-router-dom'

import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { env } from '@/lib/env'
import { supabase } from '@/lib/supabase'
import { getMessages } from '@/lib/threads'
import { cn } from '@/lib/utils'

export function ChatPage() {
  const { threadId } = useParams() as { threadId: string }
  const [input, setInput] = useState('')

  // El transport lleva el bearer (async, desde la sesión de Supabase) y moldea el
  // body al contrato del backend: { thread_id, messages }.
  const transport = useMemo(
    () =>
      new DefaultChatTransport({
        api: `${env.apiBaseUrl}/chat/stream`,
        headers: async (): Promise<Record<string, string>> => {
          const { data } = await supabase.auth.getSession()
          const token = data.session?.access_token
          return token ? { Authorization: `Bearer ${token}` } : {}
        },
        prepareSendMessagesRequest: ({ messages }) => ({
          body: { thread_id: threadId, messages },
        }),
      }),
    [threadId],
  )

  const { messages, sendMessage, setMessages, status } = useChat({ transport })

  // Al abrir/cambiar de thread, cargamos el history persistido.
  useEffect(() => {
    getMessages(threadId)
      .then((history) => {
        setMessages(
          history.map(
            (message): UIMessage => ({
              id: message.id,
              role: message.role,
              parts: [{ type: 'text', text: message.content }],
            }),
          ),
        )
      })
      .catch(() => setMessages([]))
  }, [threadId, setMessages])

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    if (!input.trim()) return
    sendMessage({ text: input })
    setInput('')
  }

  const busy = status === 'submitted' || status === 'streaming'

  return (
    <div className="flex h-full flex-col">
      <div className="flex-1 overflow-y-auto p-4">
        <div className="mx-auto flex max-w-2xl flex-col gap-4">
          {messages.map((message) => (
            <div
              key={message.id}
              className={cn(
                'rounded-lg px-4 py-2 text-sm whitespace-pre-wrap',
                message.role === 'user'
                  ? 'self-end bg-primary text-primary-foreground'
                  : 'self-start bg-muted',
              )}
            >
              {message.parts.map((part, index) =>
                part.type === 'text' ? <span key={index}>{part.text}</span> : null,
              )}
            </div>
          ))}
          {busy && (
            <p className="self-start text-sm text-muted-foreground">Escribiendo…</p>
          )}
        </div>
      </div>
      <form onSubmit={onSubmit} className="border-t p-4">
        <div className="mx-auto flex max-w-2xl gap-2">
          <Input
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="Pregunta sobre los filings…"
            disabled={busy}
          />
          <Button type="submit" disabled={busy || !input.trim()}>
            Enviar
          </Button>
        </div>
      </form>
    </div>
  )
}
