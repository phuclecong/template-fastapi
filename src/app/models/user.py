"""User model: an account holding exactly one Role by identity."""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import ForeignKey, Index, Integer, String, text
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.time import utcnow
from app.models.mixins import AuditMixin, SoftDeleteMixin
from app.models.role import ADMIN_ROLE_ID

if TYPE_CHECKING:
    from app.models.role import Role


def normalize_email(email: str) -> str:
    """Lowercase and trim an email for case-insensitive uniqueness."""
    return email.strip().lower()


class User(AuditMixin, SoftDeleteMixin, Base):
    """A person with an account, identified by a unique, case-insensitive email."""

    __tablename__ = "users"
    __table_args__ = (
        # Email uniqueness applies to live rows only, so a Deleted account's email
        # can be registered again. Mirrored by the Alembic migration.
        Index(
            "ix_users_email",
            "email",
            unique=True,
            sqlite_where=text("deleted_at IS NULL"),
            postgresql_where=text("deleted_at IS NULL"),
        ),
        # A Google subject identifies at most one live User. Like email, it is
        # released when the User is Deleted, so a later sign-in provisions a new
        # User rather than reviving the old row.
        Index(
            "ix_users_google_sub",
            "google_sub",
            unique=True,
            sqlite_where=text("deleted_at IS NULL"),
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(255))
    email: Mapped[str] = mapped_column(String(255))
    # Null for a User who signs in only with Google; a Password reset may set one.
    hashed_password: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # The Google ID token's subject. Server-managed and never returned in the
    # API, it matches a returning Google identity without trusting the email.
    google_sub: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Bumped by a Password reset; access tokens carry the value they were issued
    # with, so tokens minted before the reset stop resolving. Legacy tokens and
    # rows read as zero through the column default.
    password_version: Mapped[int] = mapped_column(Integer, default=0, server_default=text("0"))
    role_id: Mapped[str] = mapped_column(
        String(40), ForeignKey("roles.id", ondelete="RESTRICT"), index=True
    )
    # Async ORM cannot lazy-load: selectin makes every User load carry its Role.
    # Pin the join to role_id: Role's audit/delete actors also reference users, so the
    # direction of the users/roles join is otherwise ambiguous.
    role: Mapped[Role] = relationship(lazy="selectin", foreign_keys=[role_id])

    @hybrid_property
    def is_administrator(self) -> bool:
        """Whether this User holds the Administrator System Role."""
        return self.role_id == ADMIN_ROLE_ID


__all__ = ["User", "normalize_email", "utcnow"]
