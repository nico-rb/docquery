"""Rutas de chat: CRUD de threads + history y el endpoint de streaming.

`POST /chat/stream` emite el **UI Message Stream protocol del AI SDK v5** (SSE),
de momento con una respuesta *stub* de texto fijo. El contrato de eventos
(`start` → `text-start` → `text-delta`* → `text-end` → `finish` → `[DONE]`) y el
header `x-vercel-ai-ui-message-stream: v1` son lo que `useChat` espera; cuando se
implemente el agente real (Fase 5) solo cambia el origen del texto, no el protocolo.

Todo opera con un cliente user-scoped, así que RLS garantiza que cada analista solo
toca sus propios threads y mensajes.
"""

import json
from datetime import datetime
from typing import Any, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.auth.dependencies import CurrentUser, get_current_user
from app.database import chats
from app.database.supabase import user_client

router = APIRouter(prefix="/chat", tags=["chat"])


# --- Modelos del contrato HTTP ---


class ThreadCreate(BaseModel):
    title: str | None = None


class ThreadOut(BaseModel):
    id: UUID
    title: str | None
    created_at: datetime


class MessageOut(BaseModel):
    id: UUID
    role: str
    content: str
    created_at: datetime


class UIPart(BaseModel):
    type: str
    text: str | None = None


class UIMessage(BaseModel):
    role: Literal["user", "assistant"]
    parts: list[UIPart]


class StreamRequest(BaseModel):
    thread_id: UUID
    messages: list[UIMessage]


# --- CRUD de threads + history ---


@router.post("/threads", response_model=ThreadOut, status_code=status.HTTP_201_CREATED)
async def create_thread(
    body: ThreadCreate, user: CurrentUser = Depends(get_current_user)
) -> dict[str, Any]:
    client = user_client(user.access_token)
    return await chats.create_thread(client, user.id, body.title)


@router.get("/threads", response_model=list[ThreadOut])
async def list_threads(
    user: CurrentUser = Depends(get_current_user),
) -> list[dict[str, Any]]:
    client = user_client(user.access_token)
    return await chats.list_threads(client)


@router.get("/threads/{thread_id}/messages", response_model=list[MessageOut])
async def list_messages(
    thread_id: UUID, user: CurrentUser = Depends(get_current_user)
) -> list[dict[str, Any]]:
    client = user_client(user.access_token)
    if await chats.get_thread(client, thread_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Thread not found")
    return await chats.list_messages(client, thread_id)


# --- Streaming stub (AI SDK v5 UI Message Stream) ---

# Respuesta fija mientras no exista el agente. El eco de la pregunta deja claro que
# el endpoint recibió el mensaje del usuario.
_STUB_PREFIX = (
    "Soy una respuesta de prueba. Cuando el asistente esté implementado responderé "
    "con citas a los filings del corpus. Tu pregunta fue: "
)


def _last_user_text(messages: list[UIMessage]) -> str | None:
    for message in reversed(messages):
        if message.role == "user":
            text = "".join(
                part.text for part in message.parts if part.type == "text" and part.text
            )
            return text or None
    return None


def _sse(event: dict[str, Any]) -> str:
    return f"data: {json.dumps(event)}\n\n"


@router.post("/stream")
async def stream(
    body: StreamRequest, user: CurrentUser = Depends(get_current_user)
) -> StreamingResponse:
    client = user_client(user.access_token)

    if await chats.get_thread(client, body.thread_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Thread not found")

    question = _last_user_text(body.messages)
    if question is None:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "No user message with text content"
        )

    await chats.add_message(client, body.thread_id, "user", question)
    answer = f'{_STUB_PREFIX}"{question}"'

    async def event_stream():
        message_id = uuid4().hex
        text_id = uuid4().hex
        yield _sse({"type": "start", "messageId": message_id})
        yield _sse({"type": "text-start", "id": text_id})
        for word in answer.split(" "):
            yield _sse({"type": "text-delta", "id": text_id, "delta": word + " "})
        yield _sse({"type": "text-end", "id": text_id})
        yield _sse({"type": "finish"})
        yield "data: [DONE]\n\n"
        await chats.add_message(client, body.thread_id, "assistant", answer)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"x-vercel-ai-ui-message-stream": "v1"},
    )
