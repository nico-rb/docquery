"""
Paquete de modelos SQLAlchemy: un fichero por tabla.

Importar todos los modelos aquí garantiza que quedan registrados en
`Base.metadata` cuando Alembic importe el paquete para autogenerar migraciones.

Recordatorio (en cada modelo): lo específico de Postgres/Supabase NO vive en estos
ficheros, sino en la migración -> columna generada `tsvector`
(`document_chunks.search_vector`), índices HNSW (vector) y GIN (full-text + JSONB),
y RLS con sus políticas.
"""

from app.database.base import Base, TimestampMixin
from app.database.models.chat_message import ChatMessage, MessageRole
from app.database.models.chat_thread import ChatThread
from app.database.models.document_chunk import EMBEDDING_DIM, DocumentChunk
from app.database.models.message_citation import MessageCitation
from app.database.models.source_document import SourceDocument
from app.database.models.user import User

__all__ = [
    "Base",
    "TimestampMixin",
    "User",
    "ChatThread",
    "ChatMessage",
    "MessageRole",
    "MessageCitation",
    "SourceDocument",
    "DocumentChunk",
    "EMBEDDING_DIM",
]
