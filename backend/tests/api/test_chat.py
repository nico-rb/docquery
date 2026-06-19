"""Tests del backend de chat, aislados de la red: la autenticación se inyecta con
un override de dependencia y el acceso a BD se mockea en el boundary (`chats`)."""

import json
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.api import chat as chat_module
from app.auth.dependencies import CurrentUser, get_current_user
from app.main import app

client = TestClient(app)
FAKE_USER = CurrentUser(id=uuid4(), email="analyst@driftwood.com", access_token="tok")


@pytest.fixture
def auth():
    app.dependency_overrides[get_current_user] = lambda: FAKE_USER
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def fake_db(monkeypatch):
    # El cliente no se usa de verdad: las funciones de `chats` están mockeadas.
    monkeypatch.setattr(chat_module, "user_client", lambda token: object())
    return monkeypatch


# --- Auth: rechazo antes de cualquier trabajo ---


def test_list_threads_without_token_is_401():
    assert client.get("/chat/threads").status_code == 401


def test_stream_without_token_is_401():
    response = client.post(
        "/chat/stream", json={"thread_id": str(uuid4()), "messages": []}
    )
    assert response.status_code == 401


# --- CRUD ---


def test_create_thread(auth, fake_db):
    thread_id = uuid4()
    fake_db.setattr(
        chat_module.chats,
        "create_thread",
        AsyncMock(
            return_value={
                "id": str(thread_id),
                "title": "Apple revenue",
                "created_at": "2026-06-19T00:00:00+00:00",
            }
        ),
    )
    response = client.post("/chat/threads", json={"title": "Apple revenue"})
    assert response.status_code == 201
    assert response.json()["id"] == str(thread_id)


def test_history_404_when_thread_not_owned(auth, fake_db):
    fake_db.setattr(chat_module.chats, "get_thread", AsyncMock(return_value=None))
    response = client.get(f"/chat/threads/{uuid4()}/messages")
    assert response.status_code == 404


# --- Streaming stub (protocolo AI SDK v5) ---


def test_stream_emits_ai_sdk_events_and_persists(auth, fake_db):
    thread_id = uuid4()
    fake_db.setattr(
        chat_module.chats, "get_thread", AsyncMock(return_value={"id": str(thread_id)})
    )
    add_message = AsyncMock(return_value={})
    fake_db.setattr(chat_module.chats, "add_message", add_message)

    response = client.post(
        "/chat/stream",
        json={
            "thread_id": str(thread_id),
            "messages": [
                {"role": "user", "parts": [{"type": "text", "text": "revenue mix?"}]}
            ],
        },
    )

    assert response.status_code == 200
    assert response.headers["x-vercel-ai-ui-message-stream"] == "v1"

    types = []
    for line in response.text.splitlines():
        if not line.startswith("data: "):
            continue
        payload = line[len("data: ") :]
        types.append("[DONE]" if payload == "[DONE]" else json.loads(payload)["type"])

    assert types[0] == "start"
    assert types[1] == "text-start"
    assert "text-delta" in types
    assert types[-3:] == ["text-end", "finish", "[DONE]"]
    # Persistió el mensaje del usuario y la respuesta stub.
    assert add_message.await_count == 2


def test_stream_400_when_no_user_text(auth, fake_db):
    thread_id = uuid4()
    fake_db.setattr(
        chat_module.chats, "get_thread", AsyncMock(return_value={"id": str(thread_id)})
    )
    response = client.post(
        "/chat/stream",
        json={"thread_id": str(thread_id), "messages": []},
    )
    assert response.status_code == 400
