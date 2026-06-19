# Backend — Document Copilot

Servicio **FastAPI** que actúa como cerebro de Document Copilot. El navegador es un
cliente fino; toda la lógica con valor vive aquí: autorización, recuperación de
pasajes, ejecución del LLM, validación de citas y persistencia. Es el único
servicio con credenciales privilegiadas (service-role de Supabase, clave de OpenAI).

## Qué hace la aplicación

Un analista hace una pregunta en lenguaje natural sobre un corpus de filings SEC
(10-Ks). El backend responde con una respuesta **citada y verificable**, sin
inventar: si el corpus no da para responder, lo dice explícitamente.

El recorrido de una petición de chat (objetivo del producto):

1. Verifica el JWT de Supabase (`Authorization: Bearer <token>`) antes de hacer
   cualquier trabajo. Sin token válido → `401`.
2. Recupera pasajes relevantes con búsqueda híbrida: semántica (`pgvector`) +
   léxica (full-text de Postgres), fusionadas en Python con Reciprocal Rank Fusion.
3. Un agente PydanticAI genera una respuesta **solo a partir de esos pasajes**.
4. Valida que cada cita mapea a un pasaje recuperado (grounding). Si falla, devuelve
   un fallo controlado en lugar de una respuesta pulida sin soporte.
5. Hace streaming de la respuesta + citas al navegador en formato AI SDK.
6. Persiste el turno en Supabase solo tras completarse con éxito.

## Cómo levantarlo

```bash
cd backend
uv sync                                # instala deps + el paquete editable `app`
uv run uvicorn app.main:app --reload   # arranca en http://127.0.0.1:8000
```

Comprobar que responde:

```bash
curl http://127.0.0.1:8000/health      # -> {"status":"ok"}
```

Docs interactivas de la API en `http://127.0.0.1:8000/docs` (Swagger, generado por
FastAPI).
