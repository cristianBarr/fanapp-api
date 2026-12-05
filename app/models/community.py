# app/models/community.py
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    String,
    Text,
    Integer,
    Boolean,
    ForeignKey,
    DateTime,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.user import User


class CommunityRoom(Base):
    """Sala de debate creada por un hincha (partidos, elecciones, torneos...)."""

    __tablename__ = "community_rooms"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str | None] = mapped_column(String(200), nullable=True)
    category: Mapped[str] = mapped_column(
        String(30), default="general", nullable=False
    )
    created_by: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    posts_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class CommunityPost(Base):
    """Publicación del muro de la comunidad (La Tribuna)."""

    __tablename__ = "community_posts"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    author_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    room_id: Mapped[int | None] = mapped_column(
        ForeignKey("community_rooms.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    body: Mapped[str] = mapped_column(Text, nullable=False)
    # "general" o "juntada" (previa del partido)
    kind: Mapped[str] = mapped_column(
        String(20), default="general", nullable=False
    )
    place: Mapped[str | None] = mapped_column(String(120), nullable=True)

    # --- Datos de la Juntada Cuerva (solo cuando kind == "juntada") ---
    plan: Mapped[str | None] = mapped_column(String(30), nullable=True)
    scheduled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    requirements: Mapped[str | None] = mapped_column(Text, nullable=True)
    contribution: Mapped[str | None] = mapped_column(String(200), nullable=True)

    match_id: Mapped[int | None] = mapped_column(
        ForeignKey("matches.id", ondelete="SET NULL"), nullable=True
    )
    likes_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    attendees_count: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )
    is_hidden: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    author: Mapped["User"] = relationship("User", lazy="raise")

    @property
    def author_name(self) -> str:
        if not self.author:
            return "Hincha"
        return self.author.full_name or self.author.email.split("@")[0]


class CommunityLike(Base):
    """Un usuario solo puede likear una publicación una vez."""

    __tablename__ = "community_likes"
    __table_args__ = (
        UniqueConstraint("post_id", "user_id", name="uq_community_like"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    post_id: Mapped[int] = mapped_column(
        ForeignKey("community_posts.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
