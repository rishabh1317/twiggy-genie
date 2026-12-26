from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.dependencies import get_current_user
from backend.models import User

from backend.schemas.cart import (
    AddToCartRequest,
    UpdateCartRequest,
    CartResponse
)

from backend.services.cart import (
    add_to_cart,
    view_cart,
    update_cart_item,
    remove_cart_item,
    clear_cart
)


router = APIRouter(
    prefix="/api/cart",
    tags=["Cart"]
)


@router.get("", response_model=CartResponse)
def get_cart_endpoint(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return view_cart(db, current_user)


@router.post("/items", response_model=CartResponse)
def add_item_endpoint(
    request: AddToCartRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return add_to_cart(
        db,
        current_user,
        request.dish_id,
        request.quantity
    )


@router.patch(
    "/items/{dish_id}",
    response_model=CartResponse
)
def update_item_endpoint(
    dish_id: str,
    request: UpdateCartRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return update_cart_item(
        db,
        current_user,
        dish_id,
        request.quantity
    )


@router.delete(
    "/items/{dish_id}",
    response_model=CartResponse
)
def remove_item_endpoint(
    dish_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return remove_cart_item(
        db,
        current_user,
        dish_id
    )


@router.delete("", response_model=CartResponse)
def clear_cart_endpoint(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return clear_cart(db, current_user)
