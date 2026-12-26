from pydantic import BaseModel, Field, ConfigDict


class AddToCartRequest(BaseModel):
    dish_id: str = Field(pattern=r"^D[0-9]{4}$")
    quantity: int = Field(default=1, ge=1, le=100)

    model_config = ConfigDict(extra="forbid")


class UpdateCartRequest(BaseModel):
    quantity: int = Field(ge=1, le=100)

    model_config = ConfigDict(extra="forbid")


class CartItemResponse(BaseModel):
    dish_id: str
    dish_name: str
    restaurant_id: str
    restaurant_name: str
    quantity: int
    unit_price: int
    subtotal: int
    is_safe: bool
    restaurant_open: bool


class CartResponse(BaseModel):
    items: list[CartItemResponse]
    total_items: int
    distinct_items: int
    total_amount: int
    budget: int
    within_budget: bool
    requires_extra_confirmation: bool
    checkout_allowed: bool
