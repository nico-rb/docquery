// Única puerta de entrada a `import.meta.env`. Validamos al importar (boot), de modo
// que un .env mal configurado falla de inmediato y no a mitad de un flujo.

interface RawEnv {
  VITE_SUPABASE_URL?: string
  VITE_SUPABASE_ANON_KEY?: string
  VITE_API_BASE_URL?: string
}

const raw = import.meta.env as unknown as RawEnv

function required(name: keyof RawEnv): string {
  const value = raw[name]
  if (!value) {
    throw new Error(`Falta la variable de entorno requerida: ${name}`)
  }
  return value
}

export const env = {
  supabaseUrl: required('VITE_SUPABASE_URL'),
  supabaseAnonKey: required('VITE_SUPABASE_ANON_KEY'),
  apiBaseUrl: required('VITE_API_BASE_URL'),
} as const
