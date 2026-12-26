
import hashlib
import json
import secrets

from datetime import datetime, timezone, timedelta

from fastapi import HTTPException

from sqlalchemy.orm import Session, joinedload

from backend.models import (
    User,
    Order,
    OrderItem,
    Confirmation
)

from backend.enums import OrderStatus

from backend.schemas.order import (
    PreviewOrderResponse,
    ApprovalResponse,
    OrderItemResponse,
    OrderResponse,
    TrackOrderResponse
)

from backend.services.cart import (
    lock_user,
    get_cart_items,
    view_cart,
    validate_dish
)

from backend.services.delivery import (
    haversine_distance,
    calculate_eta,
    get_city_coordinates
)

from backend.services.order_status import (
    refresh_order_status,
    get_elapsed_minutes,
    get_simulation_duration,
    can_cancel_order
)


CONFIRMATION_EXPIRY_MINUTES = 5

EXTRA_CONFIRMATION_LIMIT = 2000


def generate_cart_hash(items, user: User):

    payload = {
        "user_id": user.id,
        "city": user.city,
        "address": user.address,
        "diet": user.diet,
        "allergens": sorted(user.allergens),
        "items": [
            {
                "dish_id": item.dish_id,
                "restaurant_id": item.dish.restaurant_id,
                "dish_name": item.dish.name,
                "quantity": item.quantity,
                "unit_price": item.dish.price
            }
            for item in sorted(
                items,
                key=lambda x: x.dish_id
            )
        ]
    }

    serialized = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":")
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def validate_checkout(db: Session, user: User):

    items = get_cart_items(db, user.id)

    if not items:
        raise HTTPException(
            status_code=409,
            detail="Cart is empty"
        )

    if not user.address or not user.address.strip():
        raise HTTPException(
            status_code=409,
            detail="Delivery address is required"
        )

    restaurant_ids = {
        item.dish.restaurant_id
        for item in items
    }

    if len(restaurant_ids) != 1:
        raise HTTPException(
            status_code=409,
            detail="Cart must contain dishes from one restaurant"
        )

    for item in items:
        validate_dish(item.dish, user)

    return items


def calculate_order_eta(items, user: User):

    restaurant = items[0].dish.restaurant

    user_lat, user_lng = get_city_coordinates(
        user.city
    )

    distance = haversine_distance(
        user_lat,
        user_lng,
        restaurant.lat,
        restaurant.lng
    )

    prep_minutes = max(
        item.dish.prep_minutes
        for item in items
    )

    return calculate_eta(
        distance,
        prep_minutes
    )


def preview_order(
    db: Session,
    user: User
) -> PreviewOrderResponse:

    try:
        user = lock_user(db, user.id)

        items = validate_checkout(db, user)

        cart = view_cart(db, user)

        cart_hash = generate_cart_hash(
            items,
            user
        )

        now = datetime.now(timezone.utc)

        confirmation = Confirmation(
            id=secrets.token_urlsafe(32),
            user_id=user.id,
            cart_hash=cart_hash,
            total_amount=cart.total_amount,
            requires_extra_confirmation=(
                cart.total_amount
                > EXTRA_CONFIRMATION_LIMIT
            ),
            used=False,
            expires_at=now + timedelta(
                minutes=CONFIRMATION_EXPIRY_MINUTES
            )
        )

        db.add(confirmation)

        db.flush()

        response = PreviewOrderResponse(
            confirmation_id=confirmation.id,
            cart=cart,
            delivery_address=user.address,
            eta_minutes=calculate_order_eta(
                items,
                user
            ),
            expires_at=confirmation.expires_at,
            requires_extra_confirmation=(
                confirmation.requires_extra_confirmation
            )
        )

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise


def get_valid_confirmation(
    db: Session,
    user: User,
    confirmation_id: str
):

    confirmation = db.query(Confirmation).filter(
        Confirmation.id == confirmation_id,
        Confirmation.user_id == user.id
    ).with_for_update().one_or_none()

    if confirmation is None:
        raise HTTPException(
            status_code=404,
            detail="Confirmation not found"
        )

    if confirmation.used:
        raise HTTPException(
            status_code=409,
            detail="Confirmation already used"
        )

    now = datetime.now(timezone.utc)

    if now >= confirmation.expires_at:
        raise HTTPException(
            status_code=409,
            detail="Confirmation expired. Preview again"
        )

    items = validate_checkout(db, user)

    current_hash = generate_cart_hash(
        items,
        user
    )

    if current_hash != confirmation.cart_hash:
        raise HTTPException(
            status_code=409,
            detail="Cart or delivery details changed. Preview again"
        )

    current_total = sum(
        item.quantity * item.dish.price
        for item in items
    )

    if current_total != confirmation.total_amount:
        raise HTTPException(
            status_code=409,
            detail="Order amount changed. Preview again"
        )

    return confirmation, items


def approve_order(
    db: Session,
    user: User,
    confirmation_id: str,
    extra: bool = False
) -> ApprovalResponse:

    try:
        user = lock_user(db, user.id)

        confirmation, items = get_valid_confirmation(
            db,
            user,
            confirmation_id
        )

        now = datetime.now(timezone.utc)

        if extra:

            if not confirmation.requires_extra_confirmation:
                raise HTTPException(
                    status_code=409,
                    detail="Extra confirmation is not required"
                )

            if confirmation.approved_at is None:
                raise HTTPException(
                    status_code=409,
                    detail="First approval is required"
                )

            if confirmation.extra_approved_at is None:
                confirmation.extra_approved_at = now

        else:

            if confirmation.approved_at is None:
                confirmation.approved_at = now

        ready = (
            confirmation.approved_at is not None
            and (
                not confirmation.requires_extra_confirmation
                or confirmation.extra_approved_at is not None
            )
        )

        response = ApprovalResponse(
            confirmation_id=confirmation.id,
            approved=confirmation.approved_at is not None,
            extra_confirmation_required=(
                confirmation.requires_extra_confirmation
                and confirmation.extra_approved_at is None
            ),
            ready_to_place=ready
        )

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise


def build_order_response(
    order: Order
) -> OrderResponse:

    return OrderResponse(
        id=order.id,
        restaurant_id=order.restaurant_id,
        restaurant_name=order.restaurant_name,
        delivery_address=order.delivery_address,
        city=order.city,
        items=[
            OrderItemResponse(
                dish_id=item.dish_id,
                dish_name=item.dish_name,
                quantity=item.quantity,
                unit_price=item.unit_price,
                subtotal=(
                    item.quantity
                    * item.unit_price
                )
            )
            for item in order.items
        ],
        total_amount=order.total_amount,
        status=OrderStatus(order.status),
        eta_minutes=order.eta_minutes,
        created_at=order.created_at,
        cancelled_at=order.cancelled_at
    )


def place_order(
    db: Session,
    user: User,
    confirmation_id: str
) -> OrderResponse:

    try:
        user = lock_user(db, user.id)

        confirmation, items = get_valid_confirmation(
            db,
            user,
            confirmation_id
        )

        if confirmation.approved_at is None:
            raise HTTPException(
                status_code=409,
                detail="Explicit user approval is required"
            )

        if (
            confirmation.requires_extra_confirmation
            and confirmation.extra_approved_at is None
        ):
            raise HTTPException(
                status_code=409,
                detail="Additional approval required for orders above Rs 2000"
            )

        restaurant = items[0].dish.restaurant

        order = Order(
            user_id=user.id,
            restaurant_id=restaurant.id,
            restaurant_name=restaurant.name,
            delivery_address=user.address,
            city=user.city,
            total_amount=confirmation.total_amount,
            eta_minutes=calculate_order_eta(
                items,
                user
            ),
            status=OrderStatus.PLACED.value
        )

        for item in items:

            order_item = OrderItem(
                dish_id=item.dish_id,
                dish_name=item.dish.name,
                quantity=item.quantity,
                unit_price=item.dish.price
            )

            order.items.append(order_item)

        db.add(order)

        confirmation.used = True

        for item in items:
            db.delete(item)

        db.flush()

        db.refresh(order)

        response = build_order_response(order)

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise


def get_owned_order(
    db: Session,
    user: User,
    order_id: str
):

    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == user.id
    ).with_for_update().one_or_none()

    if order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return order


def track_order(
    db: Session,
    user: User,
    order_id: str
) -> TrackOrderResponse:

    try:
        order = get_owned_order(
            db,
            user,
            order_id
        )

        status = refresh_order_status(order)

        elapsed = get_elapsed_minutes(order)

        if status == OrderStatus.CANCELLED:
            remaining = None
        else:
            remaining = max(
                0,
                get_simulation_duration(order)
                - elapsed
            )

        response = TrackOrderResponse(
            order_id=order.id,
            status=status,
            elapsed_minutes=elapsed,
            remaining_minutes=remaining,
            can_cancel=can_cancel_order(status)
        )

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise


def get_order(
    db: Session,
    user: User,
    order_id: str
) -> OrderResponse:

    try:
        order = get_owned_order(
            db,
            user,
            order_id
        )

        refresh_order_status(order)

        response = build_order_response(order)

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise


def list_orders(
    db: Session,
    user: User,
    page: int = 1,
    limit: int = 20
):

    orders = db.query(Order).options(
        joinedload(Order.items)
    ).filter(
        Order.user_id == user.id
    ).order_by(
        Order.created_at.desc(),
        Order.id
    ).offset(
        (page - 1) * limit
    ).limit(
        limit
    ).all()

    responses = []

    for order in orders:

        response = build_order_response(order)

        from backend.services.order_status import (
            calculate_order_status
        )

        response.status = calculate_order_status(order)

        responses.append(response)

    return responses


def cancel_order(
    db: Session,
    user: User,
    order_id: str
) -> OrderResponse:

    try:
        order = get_owned_order(
            db,
            user,
            order_id
        )

        status = refresh_order_status(order)

        if status == OrderStatus.CANCELLED:

            response = build_order_response(order)

            db.commit()

            return response

        if not can_cancel_order(status):

            db.commit()

            raise HTTPException(
                status_code=409,
                detail="Order can no longer be cancelled"
            )

        order.status = OrderStatus.CANCELLED.value

        order.cancelled_at = datetime.now(
            timezone.utc
        )

        db.flush()

        response = build_order_response(order)

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise
