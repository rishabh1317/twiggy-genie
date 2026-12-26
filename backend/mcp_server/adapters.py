from collections import defaultdict

from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.models import Restaurant, Dish, User
from backend.enums import VegType, Allergen

from backend.services.delivery import (
    haversine_distance,
    calculate_eta,
    get_city_coordinates
)

from backend.mcp_server.schemas import (
    MCPRestaurant,
    MCPDish,
    RestaurantSearchResult,
    MenuResult
)


def get_matching_dishes(
    db: Session,
    user: User,
    restaurant_id: str | None = None,
    cuisine: str | None = None,
    dish_name: str | None = None,
    veg_type: VegType | None = None,
    max_price: int | None = None,
    min_rating: float | None = None,
    min_spice: int | None = None,
    max_eta_minutes: int | None = None,
    exclude_allergens: list[Allergen] | None = None
):

    query = db.query(Dish, Restaurant).join(
        Restaurant,
        Dish.restaurant_id == Restaurant.id
    )

    query = query.filter(
        func.lower(Restaurant.city) == user.city.lower(),
        Restaurant.is_open.is_(True)
    )

    if restaurant_id is not None:
        query = query.filter(
            Restaurant.id == restaurant_id
        )

    if cuisine is not None:
        query = query.filter(
            Restaurant.cuisine.ilike(f"%{cuisine}%")
        )

    if dish_name is not None:
        query = query.filter(
            Dish.name.ilike(f"%{dish_name}%")
        )

    if min_rating is not None:
        query = query.filter(
            Restaurant.rating >= min_rating
        )

    if min_spice is not None:
        query = query.filter(
            Dish.spice_level >= min_spice
        )

    if veg_type is not None:
        query = query.filter(
            Dish.veg_type == veg_type.value
        )

    if user.diet == "veg":
        query = query.filter(
            Dish.veg_type == "veg"
        )

    elif user.diet == "jain":
        query = query.filter(
            Dish.veg_type == "veg",
            Dish.jain_friendly.is_(True)
        )

    elif user.diet == "eggetarian":
        query = query.filter(
            Dish.veg_type.in_(["veg", "egg"])
        )

    elif user.diet != "nonveg":
        raise ValueError("Unsupported user diet")

    restricted = set(user.allergens or [])

    restricted.update(
        allergen.value
        for allergen in (exclude_allergens or [])
    )

    if restricted:
        query = query.filter(
            ~Dish.allergens.overlap(sorted(restricted))
        )

    if max_price is None:
        max_price = user.budget

    if max_price is not None:
        query = query.filter(
            Dish.price <= max_price
        )

    user_lat, user_lng = get_city_coordinates(
        user.city
    )

    results = []

    for dish, restaurant in query.all():

        distance = haversine_distance(
            user_lat,
            user_lng,
            restaurant.lat,
            restaurant.lng
        )

        eta = calculate_eta(
            distance,
            dish.prep_minutes
        )

        if (
            max_eta_minutes is not None
            and eta > max_eta_minutes
        ):
            continue

        results.append(
            (dish, restaurant, eta)
        )

    return results


def search_restaurants_service(
    db: Session,
    user: User,
    page: int = 1,
    limit: int = 20,
    **filters
) -> RestaurantSearchResult:

    matches = get_matching_dishes(
        db,
        user,
        **filters
    )

    grouped = defaultdict(list)

    for dish, restaurant, eta in matches:

        grouped[restaurant.id].append(
            (dish, restaurant, eta)
        )

    results = []

    for restaurant_id, entries in grouped.items():

        restaurant = entries[0][1]

        results.append(
            MCPRestaurant(
                restaurant_id=restaurant.id,
                name=restaurant.name,
                city=restaurant.city,
                cuisine=restaurant.cuisine,
                rating=restaurant.rating,
                is_open=restaurant.is_open,
                matching_dishes=len(entries),
                min_price=min(
                    entry[0].price
                    for entry in entries
                ),
                eta_minutes=min(
                    entry[2]
                    for entry in entries
                )
            )
        )

    results.sort(
        key=lambda r: (
            -r.rating,
            r.eta_minutes,
            r.min_price,
            r.restaurant_id
        )
    )

    start = (page - 1) * limit

    return RestaurantSearchResult(
        restaurants=results[start:start + limit],
        total=len(results),
        page=page,
        limit=limit
    )


def get_menu_service(
    db: Session,
    user: User,
    restaurant_id: str,
    page: int = 1,
    limit: int = 30,
    **filters
) -> MenuResult:

    restaurant = db.get(
        Restaurant,
        restaurant_id
    )

    if restaurant is None:
        raise ValueError("Restaurant not found")

    if restaurant.city.lower() != user.city.lower():
        raise ValueError(
            "Restaurant is outside your delivery city"
        )

    if not restaurant.is_open:
        raise ValueError("Restaurant is closed")

    matches = get_matching_dishes(
        db,
        user,
        restaurant_id=restaurant_id,
        **filters
    )

    results = []

    for dish, restaurant, eta in matches:

        results.append(
            MCPDish(
                dish_id=dish.id,
                restaurant_id=restaurant.id,
                name=dish.name,
                veg_type=dish.veg_type,
                jain_friendly=dish.jain_friendly,
                allergens=dish.allergens,
                price=dish.price,
                spice_level=dish.spice_level,
                rating=dish.rating,
                eta_minutes=eta
            )
        )

    results.sort(
        key=lambda d: (
            -d.rating,
            d.price,
            d.dish_id
        )
    )

    start = (page - 1) * limit

    return MenuResult(
        restaurant_id=restaurant.id,
        restaurant_name=restaurant.name,
        dishes=results[start:start + limit],
        total=len(results),
        page=page,
        limit=limit
    )

