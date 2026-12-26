from datetime import datetime

from pydantic import BaseModel, Field, ConfigDict

from backend.enums import OrderStatus
from backend.schemas.cart import CartResponse


class PreviewOrderResponse(BaseModel):
    confirmation_id: str
    cart: CartResponse
    delivery_address: str
    eta_minutes: int
    expires_at: datetime
    requires_extra_confirmation: bool


class ApproveOrderRequest(BaseModel):
    confirmation_id: str = Field(
        min_length=20,
        max_length=100
    )

    model_config = ConfigDict(extra="forbid")


class ApprovalResponse(BaseModel):
    confirmation_id: str
    approved: bool
    extra_confirmation_required: bool
    ready_to_place: bool


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(
        min_length=20,
        max_length=100
    )

    model_config = ConfigDict(extra="forbid")


class OrderItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    quantity: int
    unit_price: int
    subtotal: int


class OrderResponse(BaseModel):
    id: str
    restaurant_id: str
    restaurant_name: str
    delivery_address: str
    city: str
    items: list[OrderItemResponse]
    total_amount: int
    status: OrderStatus
    eta_minutes: int
    created_at: datetime
    cancelled_at: datetime | None


class TrackOrderResponse(BaseModel):
    order_id: str
    status: OrderStatus
    elapsed_minutes: int
    remaining_minutes: int | None
    can_cancel: bool
