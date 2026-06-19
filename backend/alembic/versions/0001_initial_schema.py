"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-06-10

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Debe coincidir con app.database.models.document_chunk.EMBEDDING_DIM y con
# settings.openai_embedding_dimensions.
EMBEDDING_DIM = 1536


def upgrade() -> None:
    op.execute("create extension if not exists vector")

    # Tipo enum creado explícitamente (create_type=False en la columna) para evitar
    # el doble-create que da problemas si se deja a la creación de la tabla.
    message_role = postgresql.ENUM("user", "assistant", name="message_role")
    message_role.create(op.get_bind(), checkfirst=True)

    # --- users (PK = auth.users.id de Supabase Auth) ---
    op.create_table(
        "users",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("auth.users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("email", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    # --- source_documents ---
    op.create_table(
        "source_documents",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("ticker", sa.String(), nullable=False),
        sa.Column("company", sa.String(), nullable=False),
        sa.Column("filing_type", sa.String(), nullable=False),
        sa.Column("filing_date", sa.Date(), nullable=False),
        sa.Column("fiscal_year", sa.Integer(), nullable=False),
        sa.Column("accession_number", sa.String(), nullable=False),
        sa.Column("source_url", sa.String(), nullable=True),
        sa.Column("content_markdown", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("accession_number", name="uq_source_accession"),
    )

    # --- chat_threads ---
    op.create_table(
        "chat_threads",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_chat_threads_user_id", "chat_threads", ["user_id"])

    # --- chat_messages ---
    op.create_table(
        "chat_messages",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "thread_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("chat_threads.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "role",
            postgresql.ENUM(
                "user", "assistant", name="message_role", create_type=False
            ),
            nullable=False,
        ),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("ai_sdk_message", postgresql.JSONB(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_chat_messages_thread_id", "chat_messages", ["thread_id"])

    # --- document_chunks ---
    op.create_table(
        "document_chunks",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "document_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("source_documents.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(EMBEDDING_DIM), nullable=False),
        sa.Column("token_count", sa.Integer(), nullable=False),
        sa.Column("metadata", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "document_id", "chunk_index", name="uq_chunk_document_index"
        ),
    )
    op.create_index("ix_document_chunks_document_id", "document_chunks", ["document_id"])

    # --- message_citations ---
    op.create_table(
        "message_citations",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column(
            "message_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("chat_messages.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "chunk_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("document_chunks.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_message_citations_message_id", "message_citations", ["message_id"]
    )
    op.create_index(
        "ix_message_citations_chunk_id", "message_citations", ["chunk_id"]
    )

    # --- Columna generada tsvector (full-text léxico) ---
    # Autogenerate no infiere columnas generadas; va explícita.
    op.execute(
        "alter table document_chunks "
        "add column search_vector tsvector "
        "generated always as (to_tsvector('english', content)) stored"
    )

    # --- Índices especializados ---
    op.execute(
        "create index ix_document_chunks_embedding on document_chunks "
        "using hnsw (embedding vector_cosine_ops)"
    )
    op.execute(
        "create index ix_document_chunks_search_vector on document_chunks "
        "using gin (search_vector)"
    )
    op.execute(
        "create index ix_document_chunks_metadata on document_chunks "
        "using gin (metadata jsonb_path_ops)"
    )

    _enable_rls()


def _enable_rls() -> None:
    # Tablas por-usuario: RLS + políticas de propiedad. El acceso con el JWT del
    # usuario solo ve sus filas; el backend con service-role bypassa RLS para
    # escrituras privilegiadas atadas explícitamente al user_id autenticado.
    op.execute("alter table users enable row level security")
    op.execute("create policy users_self on users for select using (id = auth.uid())")

    op.execute("alter table chat_threads enable row level security")
    op.execute(
        "create policy chat_threads_owner on chat_threads for all "
        "using (user_id = auth.uid()) with check (user_id = auth.uid())"
    )

    op.execute("alter table chat_messages enable row level security")
    op.execute(
        "create policy chat_messages_owner on chat_messages for all "
        "using (exists (select 1 from chat_threads t "
        "where t.id = chat_messages.thread_id and t.user_id = auth.uid())) "
        "with check (exists (select 1 from chat_threads t "
        "where t.id = chat_messages.thread_id and t.user_id = auth.uid()))"
    )

    op.execute("alter table message_citations enable row level security")
    op.execute(
        "create policy message_citations_owner on message_citations for all "
        "using (exists (select 1 from chat_messages m "
        "join chat_threads t on t.id = m.thread_id "
        "where m.id = message_citations.message_id and t.user_id = auth.uid())) "
        "with check (exists (select 1 from chat_messages m "
        "join chat_threads t on t.id = m.thread_id "
        "where m.id = message_citations.message_id and t.user_id = auth.uid()))"
    )

    # Corpus (documentos + chunks): RLS activado SIN política pública. Solo el
    # backend con service-role accede; la recuperación nunca ocurre en el navegador.
    op.execute("alter table source_documents enable row level security")
    op.execute("alter table document_chunks enable row level security")


def downgrade() -> None:
    # Orden inverso seguro para las FKs. Las políticas, índices y la columna
    # generada caen al borrar cada tabla.
    op.drop_table("message_citations")
    op.drop_table("document_chunks")
    op.drop_table("chat_messages")
    op.drop_table("chat_threads")
    op.drop_table("source_documents")
    op.drop_table("users")
    postgresql.ENUM(name="message_role").drop(op.get_bind(), checkfirst=True)
    # La extensión `vector` no se elimina: puede ser compartida por otros objetos.
