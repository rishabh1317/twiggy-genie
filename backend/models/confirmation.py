from sqlalchemy import (
    Column,
    String,
    Integer,
    Boolean,
    ForeignKey,
    DateTime,
    func
)

from backend.database import Base


class Confirmation(Base):
    __tablename__ = "confirmations"

    id = Column(
        String,
        primary_key=True
    )

    user_id = Column(
        String,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    cart_hash = Column(
        String(64),
        nullable=False
    )

    total_amount = Column(
        Integer,
        nullable=False
    )

    requires_extra_confirmation = Column(
        Boolean,
        default=False,
        nullable=False
    )

    approved_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    extra_approved_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    used = Column(
        Boolean,
        default=False,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=False
    )
