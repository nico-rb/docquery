import uuid
from typing import TYPE_CHECKING

from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, Integer, Text, UniqueConstraint, text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.source_document import SourceDocument

# Debe coincidir con settings.openai_embedding_dimensions y con la migración.
EMBEDDING_DIM = 1536


class DocumentChunk(TimestampMixin, Base):
    __tablename__ = "document_chunks"
    __table_args__ = (
        UniqueConstraint("document_id", "chunk_index", name="uq_chunk_document_index"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("source_documents.id", ondelete="CASCADE"),
        nullable=False,
    )
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM), nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, nullable=False)
    # `metadata` es atributo reservado en SQLAlchemy declarative -> atributo Python
    # `chunk_metadata`, columna real "metadata". Lleva ticker, company, filing_type,
    # filing_date, year, accession, page, section y offsets de origen.
    chunk_metadata: Mapped[dict] = mapped_column("metadata", JSONB, nullable=False)

    # search_vector (tsvector generado) -> se añade en la migración, no aquí.

    document: Mapped["SourceDocument"] = relationship(back_populates="chunks")
