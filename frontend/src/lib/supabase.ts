import { createClient } from '@supabase/supabase-js'

import { env } from '@/lib/env'

// Cliente único user-scoped (anon key). Persiste la sesión en el navegador y la
// refresca sola; de aquí sale el access token que `lib/http` adjunta a las
// llamadas al backend.
export const supabase = createClient(env.supabaseUrl, env.supabaseAnonKey)
