import type { ReactNode } from 'react'
import { Navigate } from 'react-router-dom'

import { useAuth } from '@/lib/auth'

// Bloquea las rutas privadas: sin sesión, redirige a /login. Mientras Supabase aún
// está recuperando la sesión (`loading`) no renderiza nada, para no rebotar a
// /login a un usuario que sí estaba autenticado.
export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { session, loading } = useAuth()

  if (loading) {
    return null
  }
  if (!session) {
    return <Navigate to="/login" replace />
  }
  return <>{children}</>
}
