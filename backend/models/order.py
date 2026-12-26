from uuid import uuid4

from sqlalchemy import (
    Column,
    String,
    Integer,
    ForeignKey,
    DateTime,
    CheckConstraint,
    Text,
    func
)

from sqlalchemy.orm import relationship

from backend.database import Base
from backend.enums import OrderStatus


class Order(Base):
    __tablename__ = "orders"

    id = Column(
        String,
        primary_key=True,
        default=lambda: str(uuid4())
    )

    user_id = Column(
        String,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    restaurant_id = Column(
        String,
        ForeignKey("restaurants.id"),
        nullable=False
    )

    restaurant_name = Column(
        String,
        nullable=False
    )

    delivery_address = Column(
        Text,
        nullable=False
    )

    city = Column(
        String,
        nullable=False
    )

    total_amount = Column(
        Integer,
        nullable=False
    )

    eta_minutes = Column(
        Integer,
        nullable=False
    )

    status = Column(
        String,
        default=OrderStatus.PLACED.value,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    cancelled_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint("total_amount >= 0"),
        CheckConstraint("eta_minutes >= 0"),
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    order_id = Column(
        String,
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    dish_id = Column(
        String,
        nullable=False
    )

    dish_name = Column(
        String,
        nullable=False
    )

    quantity = Column(
        Integer,
        nullable=False
    )

    unit_price = Column(
        Integer,
        nullable=False
    )

    order = relationship(
        "Order",
        back_populates="items"
    )

    __table_args__ = (
        CheckConstraint("quantity >= 1"),
        CheckConstraint("unit_price >= 0"),
    )
