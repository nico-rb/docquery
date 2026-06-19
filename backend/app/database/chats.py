"""Helpers de acceso a threads y mensajes de chat.

Todas las funciones operan a través de un cliente Supabase **user-scoped**: las
políticas RLS (`auth.uid()`) ya filtran a las filas del usuario autenticado, así
que aquí no repetimos el filtrado por `user_id` (salvo en el INSERT, donde el valor
debe coincidir con `auth.uid()` para pasar el `with check` de la política).

Devuelven los dicts crudos de PostgREST; la validación y el shape del contrato HTTP
viven en los modelos Pydantic de `app/api/chat.py` (validación solo en el borde).
"""

from typing import Any
from uuid import UUID

from supabase import AsyncClient


async def create_thread(
    client: AsyncClient, user_id: UUID, title: str | None = None
) -> dict[str, Any]:
    response = await (
        client.table("chat_threads")
        .insert({"user_id": str(user_id), "title": title})
        .execute()
    )
    return response.data[0]


async def list_threads(client: AsyncClient) -> list[dict[str, Any]]:
    response = await (
        client.table("chat_threads")
        .select("*")
        .order("created_at", desc=True)
        .execute()
    )
    return response.data


async def get_thread(client: AsyncClient, thread_id: UUID) -> dict[str, Any] | None:
    response = await (
        client.table("chat_threads").select("*").eq("id", str(thread_id)).execute()
    )
    return response.data[0] if response.data else None


async def list_messages(
    client: AsyncClient, thread_id: UUID
) -> list[dict[str, Any]]:
    response = await (
        client.table("chat_messages")
        .select("*")
        .eq("thread_id", str(thread_id))
        .order("created_at")
        .execute()
    )
    return response.data


async def add_message(
    client: AsyncClient,
    thread_id: UUID,
    role: str,
    content: str,
    ai_sdk_message: dict[str, Any] | None = None,
) -> dict[str, Any]:
    response = await (
        client.table("chat_messages")
        .insert(
            {
                "thread_id": str(thread_id),
                "role": role,
                "content": content,
                "ai_sdk_message": ai_sdk_message,
            }
        )
        .execute()
    )
    return response.data[0]
