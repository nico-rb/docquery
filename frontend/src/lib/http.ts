import { env } from '@/lib/env'
import { supabase } from '@/lib/supabase'

// `isNetworkError` separa fallos de red/CORS (no hubo respuesta HTTP) de errores
// con status (401/403/404/502…), para que la UI los muestre de forma distinta.
export class ApiError extends Error {
  readonly status: number
  readonly isNetworkError: boolean

  constructor(message: string, status: number, isNetworkError = false) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.isNetworkError = isNetworkError
  }
}

const DEFAULT_TIMEOUT_MS = 30_000

type Method = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'

export async function request<T>(
  method: Method,
  path: string,
  body?: unknown,
): Promise<T> {
  const { data } = await supabase.auth.getSession()
  const token = data.session?.access_token

  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), DEFAULT_TIMEOUT_MS)

  let response: Response
  try {
    response = await fetch(`${env.apiBaseUrl}${path}`, {
      method,
      headers: {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    })
  } catch {
    // fetch solo rechaza por red/CORS/abort, nunca por un status HTTP de error.
    throw new ApiError('No se pudo contactar con el servidor', 0, true)
  } finally {
    clearTimeout(timeout)
  }

  if (!response.ok) {
    throw new ApiError(`Error ${response.status}`, response.status)
  }

  if (response.status === 204) {
    return undefined as T
  }
  return (await response.json()) as T
}
