import { useEffect, useState } from 'react'
import { Link, Outlet, useNavigate, useParams } from 'react-router-dom'

import { Button } from '@/components/ui/button'
import { supabase } from '@/lib/supabase'
import { createThread, listThreads, type Thread } from '@/lib/threads'
import { cn } from '@/lib/utils'

// Shell de la zona autenticada: sidebar con las conversaciones del analista
// (RLS garantiza que solo son las suyas) + el chat activo en el <Outlet />.
export function ChatLayout() {
  const navigate = useNavigate()
  const { threadId } = useParams()
  const [threads, setThreads] = useState<Thread[]>([])

  useEffect(() => {
    listThreads()
      .then(setThreads)
      .catch(() => setThreads([]))
  }, [])

  async function handleNew() {
    const thread = await createThread()
    setThreads((prev) => [thread, ...prev])
    navigate(`/chat/${thread.id}`)
  }

  return (
    <div className="flex h-svh">
      <aside className="flex w-64 flex-col border-r bg-muted/30">
        <div className="p-3">
          <Button className="w-full" onClick={handleNew}>
            Nueva conversación
          </Button>
        </div>
        <nav className="flex-1 space-y-1 overflow-y-auto px-2">
          {threads.map((thread) => (
            <Link
              key={thread.id}
              to={`/chat/${thread.id}`}
              className={cn(
                'block truncate rounded-md px-3 py-2 text-sm',
                thread.id === threadId ? 'bg-accent font-medium' : 'hover:bg-accent/50',
              )}
            >
              {thread.title ?? 'Nueva conversación'}
            </Link>
          ))}
        </nav>
        <div className="border-t p-3">
          <Button
            variant="outline"
            className="w-full"
            onClick={() => supabase.auth.signOut()}
          >
            Cerrar sesión
          </Button>
        </div>
      </aside>
      <main className="flex-1 overflow-hidden">
        <Outlet />
      </main>
    </div>
  )
}
