from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.database import get_db
from backend.models import Restaurant, Dish
from backend.schemas import RestaurantResponse, DishResponse
from backend.enums import VegType, Allergen

router = APIRouter(
    prefix="/api/restaurants",
    tags=["Restaurants"]
)

@router.get("", response_model=list[RestaurantResponse])
def get_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    is_open: bool | None = None,
    db: Session = Depends(get_db)
):
    query = db.query(Restaurant)

    if city is not None:
        query = query.filter(
            func.lower(Restaurant.city) == city.lower()
        )

    if cuisine is not None:
        query = query.filter(
            func.lower(Restaurant.cuisine) == cuisine.lower()
        )

    if min_rating is not None:
        query = query.filter(
            Restaurant.rating >= min_rating
        )

    if is_open is not None:
        query = query.filter(
            Restaurant.is_open == is_open
        )

    return query.all()


@router.get("/{restaurant_id}", response_model=RestaurantResponse)
def get_restaurant(
    restaurant_id: str,
    db: Session = Depends(get_db)
):
    restaurant = db.get(Restaurant, restaurant_id)

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    return restaurant


@router.get(
    "/{restaurant_id}/menu",
    response_model=list[DishResponse]
)
def get_menu(
    restaurant_id: str,
    veg_type: VegType | None = None,
    max_price: int | None = Query(default=None, ge=0),
    jain_friendly: bool | None = None,
    min_spice: int | None = Query(default=None, ge=0, le=5),
    exclude_allergen: Allergen | None = None,
    exclude_allergens: list[Allergen] | None = Query(default=None),
    max_prep_minutes: int | None = Query(default=None, ge=0),
    db: Session = Depends(get_db)
):
    restaurant = db.get(Restaurant, restaurant_id)

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    query = db.query(Dish).filter(
        Dish.restaurant_id == restaurant_id
    )

    if veg_type is not None:
        query = query.filter(
            Dish.veg_type == veg_type.value
        )

    if max_price is not None:
        query = query.filter(
            Dish.price <= max_price
        )

    if jain_friendly is not None:
        query = query.filter(
            Dish.jain_friendly == jain_friendly
        )

    if min_spice is not None:
        query = query.filter(
            Dish.spice_level >= min_spice
        )

    restricted = [
        allergen.value
        for allergen in (exclude_allergens or [])
    ]

    if exclude_allergen is not None:
        restricted.append(exclude_allergen.value)

    if restricted:
        query = query.filter(
            ~Dish.allergens.overlap(restricted)
        )

    if max_prep_minutes is not None:
        query = query.filter(
            Dish.prep_minutes <= max_prep_minutes
        )

    return query.all()

