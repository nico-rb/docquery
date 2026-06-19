"""Clientes Supabase para el backend, en dos modos deliberadamente separados.

- **user-scoped** (`user_client`): anon key + el JWT del usuario en `Authorization`.
  PostgREST ejecuta las queries bajo ese JWT, así que **RLS las filtra con
  `auth.uid()`**. Es el modo por defecto para todo lo que actúa en nombre del usuario.
- **service-role** (`service_client`): la service-role key, que **bypassa RLS**. Solo
  para trabajo de backend privilegiado (escrituras del corpus en ingesta, o
  operaciones atadas explícitamente a un `user_id` ya verificado). Nunca se expone
  al navegador.

Construir el cliente es síncrono y no hace red: al pasar el header de auth en las
opciones, `AsyncClient.create()` no aportaría nada, de modo que usamos el
constructor directamente. El I/O real (`.execute()`) sí es async.
"""

from functools import lru_cache

from supabase import AsyncClient, AsyncClientOptions

from app.config import settings

# Código server-side: no hay sesión de usuario que refrescar ni que persistir.
_SERVER_OPTIONS = {"auto_refresh_token": False, "persist_session": False}


def user_client(access_token: str) -> AsyncClient:
    """Cliente atado al JWT del usuario; sus queries respetan RLS (`auth.uid()`)."""
    options = AsyncClientOptions(
        headers={"Authorization": f"Bearer {access_token}"},
        **_SERVER_OPTIONS,
    )
    return AsyncClient(settings.supabase_url, settings.supabase_anon_key, options)


@lru_cache(maxsize=1)
def service_client() -> AsyncClient:
    """Cliente con service-role; **bypassa RLS**. Solo para backend privilegiado.

    Cacheado: es stateless entre usuarios y así se reutiliza el pool HTTP subyacente.
    """
    options = AsyncClientOptions(**_SERVER_OPTIONS)
    return AsyncClient(
        settings.supabase_url, settings.supabase_service_role_key, options
    )
