from math import ceil

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from backend.models import Restaurant, Dish, User

from backend.schemas.search import (
    SearchRequest,
    SearchResult,
    SearchResponse,
    SortBy
)

from backend.schemas.dish import DishResponse
from backend.schemas.restaurant import RestaurantResponse

from backend.services.guardrails import (
    apply_profile_filters
)

from backend.services.delivery import (
    haversine_distance,
    calculate_eta,
    get_city_coordinates
)


def search_food(
    db: Session,
    user: User,
    request: SearchRequest
) -> SearchResponse:

    query = db.query(Dish, Restaurant).join(
        Restaurant,
        Dish.restaurant_id == Restaurant.id
    )

    query = query.filter(
        Restaurant.city == user.city,
        Restaurant.is_open.is_(True)
    )

    query = apply_profile_filters(query, user)

    effective_budget = (
        request.max_price
        if request.max_price is not None
        else user.budget
    )

    query = query.filter(
        Dish.price <= effective_budget
    )

    if request.keyword:
        keyword = f"%{request.keyword.strip()}%"

        query = query.filter(
            or_(
                Dish.name.ilike(keyword),
                Restaurant.name.ilike(keyword)
            )
        )

    if request.cuisine:
        query = query.filter(
            func.lower(Restaurant.cuisine)
            == request.cuisine.lower()
        )

    if request.veg_type is not None:
        query = query.filter(
            Dish.veg_type == request.veg_type.value
        )

    if request.jain_friendly is not None:
        query = query.filter(
            Dish.jain_friendly == request.jain_friendly
        )

    if request.min_rating is not None:
        query = query.filter(
            Restaurant.rating >= request.min_rating
        )

    if request.min_spice is not None:
        query = query.filter(
            Dish.spice_level >= request.min_spice
        )

    if request.exclude_allergens:
        restricted = [
            allergen.value
            for allergen in request.exclude_allergens
        ]

        query = query.filter(
            ~Dish.allergens.overlap(restricted)
        )

    if request.lat is not None:
        user_lat = request.lat
        user_lng = request.lng
        location_source = "provided_coordinates"
    else:
        user_lat, user_lng = get_city_coordinates(
            user.city
        )
        location_source = "city_center"

    rows = query.all()

    results = []
    distance_cache = {}

    for dish, restaurant in rows:

        if restaurant.id not in distance_cache:
            distance_cache[restaurant.id] = (
                haversine_distance(
                    user_lat,
                    user_lng,
                    restaurant.lat,
                    restaurant.lng
                )
            )

        distance = distance_cache[restaurant.id]

        eta = calculate_eta(
            distance,
            dish.prep_minutes
        )

        if request.max_eta is not None:
            if eta > request.max_eta:
                continue

        result = SearchResult(
            dish=DishResponse.model_validate(dish),
            restaurant=RestaurantResponse.model_validate(
                restaurant
            ),
            distance_km=distance,
            eta_minutes=eta
        )

        results.append(result)

    if request.sort_by == SortBy.PRICE:
        results.sort(
            key=lambda x: (x.dish.price, x.dish.id)
        )

    elif request.sort_by == SortBy.ETA:
        results.sort(
            key=lambda x: (x.eta_minutes, x.dish.id)
        )

    elif request.sort_by == SortBy.DISTANCE:
        results.sort(
            key=lambda x: (x.distance_km, x.dish.id)
        )

    else:
        results.sort(
            key=lambda x: (-x.restaurant.rating, x.dish.id)
        )

    total = len(results)

    start = (request.page - 1) * request.limit
    end = start + request.limit

    paginated = results[start:end]

    return SearchResponse(
        total=total,
        page=request.page,
        limit=request.limit,
        total_pages=ceil(total / request.limit),
        location_source=location_source,
        effective_budget=effective_budget,
        results=paginated
    )
