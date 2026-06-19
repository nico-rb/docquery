import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.database.models.chat_thread import ChatThread


class User(TimestampMixin, Base):
    __tablename__ = "users"

    # Una fila por usuario autenticado; la PK ES el id de Supabase Auth.
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("auth.users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    email: Mapped[str | None] = mapped_column(String, nullable=True)

    threads: Mapped[list["ChatThread"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
