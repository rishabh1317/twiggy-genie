from fastapi import HTTPException

from sqlalchemy.orm import Session, joinedload

from backend.models import User, Dish, CartItem

from backend.schemas.cart import (
    CartItemResponse,
    CartResponse
)

from backend.services.guardrails import (
    is_diet_compatible,
    has_restricted_allergens,
    is_dish_safe
)


def lock_user(db: Session, user_id: str):
    user = db.query(User).filter(
        User.id == user_id
    ).populate_existing().with_for_update().one_or_none()

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="User not found"
        )

    return user


def get_cart_items(db: Session, user_id: str):
    return db.query(CartItem).options(
        joinedload(CartItem.dish).joinedload(Dish.restaurant)
    ).filter(
        CartItem.user_id == user_id
    ).order_by(
        CartItem.id
    ).all()


def validate_dish(dish: Dish, user: User):
    if not dish.restaurant.is_open:
        raise HTTPException(
            status_code=409,
            detail="Restaurant is closed"
        )

    if dish.restaurant.city != user.city:
        raise HTTPException(
            status_code=409,
            detail="Restaurant is outside your city"
        )

    if not is_diet_compatible(dish, user.diet):
        raise HTTPException(
            status_code=409,
            detail="Dish violates your dietary preference"
        )

    if has_restricted_allergens(dish, user.allergens):
        raise HTTPException(
            status_code=409,
            detail="Dish contains a restricted allergen"
        )


def view_cart(db: Session, user: User) -> CartResponse:

    items = get_cart_items(db, user.id)

    response_items = []

    total_amount = 0
    total_items = 0
    checkout_allowed = bool(items)

    for item in items:

        dish = item.dish
        restaurant = dish.restaurant

        subtotal = dish.price * item.quantity

        safe = is_dish_safe(dish, user)

        if (
            not safe
            or not restaurant.is_open
            or restaurant.city != user.city
        ):
            checkout_allowed = False

        total_amount += subtotal
        total_items += item.quantity

        response_items.append(
            CartItemResponse(
                dish_id=dish.id,
                dish_name=dish.name,
                restaurant_id=restaurant.id,
                restaurant_name=restaurant.name,
                quantity=item.quantity,
                unit_price=dish.price,
                subtotal=subtotal,
                is_safe=safe,
                restaurant_open=restaurant.is_open
            )
        )

    return CartResponse(
        items=response_items,
        total_items=total_items,
        distinct_items=len(response_items),
        total_amount=total_amount,
        budget=user.budget,
        within_budget=total_amount <= user.budget,
        requires_extra_confirmation=total_amount > 2000,
        checkout_allowed=checkout_allowed
    )

def add_to_cart(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int
) -> CartResponse:

    try:
        user = lock_user(db, user.id)

        if not 1 <= quantity <= 100:
            raise HTTPException(
                status_code=422,
                detail="Invalid quantity"
            )

        dish = db.get(Dish, dish_id)

        if dish is None:
            raise HTTPException(
                status_code=404,
                detail="Dish not found"
            )

        validate_dish(dish, user)

        items = get_cart_items(db, user.id)

        existing_item = None

        for item in items:

            if item.dish.restaurant_id != dish.restaurant_id:
                raise HTTPException(
                    status_code=409,
                    detail="Clear your cart before adding food from another restaurant"
                )

            if item.dish_id == dish_id:
                existing_item = item

        if existing_item is not None:

            new_quantity = existing_item.quantity + quantity

            if new_quantity > 100:
                raise HTTPException(
                    status_code=422,
                    detail="Maximum quantity is 100"
                )

            existing_item.quantity = new_quantity

        else:

            item = CartItem(
                user_id=user.id,
                dish_id=dish_id,
                quantity=quantity
            )

            db.add(item)

        db.flush()

        response = view_cart(db, user)

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise


def update_cart_item(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int
) -> CartResponse:

    try:
        user = lock_user(db, user.id)

        if not 1 <= quantity <= 100:
            raise HTTPException(
                status_code=422,
                detail="Invalid quantity"
            )

        item = db.query(CartItem).filter(
            CartItem.user_id == user.id,
            CartItem.dish_id == dish_id
        ).first()

        if item is None:
            raise HTTPException(
                status_code=404,
                detail="Cart item not found"
            )

        if quantity > item.quantity:
            validate_dish(item.dish, user)

        item.quantity = quantity

        db.flush()

        response = view_cart(db, user)

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise


def remove_cart_item(
    db: Session,
    user: User,
    dish_id: str
) -> CartResponse:

    try:
        user = lock_user(db, user.id)

        item = db.query(CartItem).filter(
            CartItem.user_id == user.id,
            CartItem.dish_id == dish_id
        ).first()

        if item is None:
            raise HTTPException(
                status_code=404,
                detail="Cart item not found"
            )

        db.delete(item)

        db.flush()

        response = view_cart(db, user)

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise


def clear_cart(
    db: Session,
    user: User
) -> CartResponse:

    try:
        user = lock_user(db, user.id)

        items = get_cart_items(db, user.id)

        for item in items:
            db.delete(item)

        db.flush()

        response = view_cart(db, user)

        db.commit()

        return response

    except Exception:
        db.rollback()
        raise
