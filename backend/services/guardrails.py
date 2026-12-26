from backend.models import Dish, User


ALLOWED_VEG_TYPES = {
    "veg": {"veg"},
    "jain": {"veg"},
    "eggetarian": {"veg", "egg"},
    "nonveg": {"veg", "egg", "nonveg"}
}


def is_diet_compatible(dish: Dish, diet: str):
    allowed = ALLOWED_VEG_TYPES.get(diet, set())

    if dish.veg_type not in allowed:
        return False

    if diet == "jain" and not dish.jain_friendly:
        return False

    return True


def has_restricted_allergens(dish: Dish, allergens):
    dish_allergens = set(dish.allergens)

    restricted = set(allergens)

    return bool(dish_allergens & restricted)


def is_dish_safe(dish: Dish, user: User):
    if not is_diet_compatible(dish, user.diet):
        return False

    if has_restricted_allergens(dish, user.allergens):
        return False

    return True


def apply_profile_filters(query, user: User):
    allowed = ALLOWED_VEG_TYPES.get(
        user.diet,
        set()
    )

    query = query.filter(
        Dish.veg_type.in_(sorted(allowed))
    )

    if user.diet == "jain":
        query = query.filter(
            Dish.jain_friendly.is_(True)
        )

    if user.allergens:
        query = query.filter(
            ~Dish.allergens.overlap(user.allergens)
        )

    return query
