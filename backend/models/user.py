
import uuid

from sqlalchemy import Column, String, Integer, DateTime, Boolean, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import relationship

from backend.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(
        String,
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    name = Column(String, nullable=False)

    email = Column(
        String,
        unique=True,
        nullable=False,
        index=True
    )

    hashed_password = Column(String, nullable=False)

    city = Column(String, nullable=False)

    address = Column(String, nullable=True)

    diet = Column(String, nullable=False, default="nonveg")

    allergens = Column(
        ARRAY(String),
        nullable=False,
        default=list
    )

    budget = Column(Integer, nullable=False, default=500)

    is_eval = Column(Boolean, nullable=False, default=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    cart_items = relationship(
        "CartItem",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True
    )
