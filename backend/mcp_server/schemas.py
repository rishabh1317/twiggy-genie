from pydantic import BaseModel

from backend.enums import VegType, Allergen


class MCPRestaurant(BaseModel):

    restaurant_id: str
    name: str
    city: str
    cuisine: str
    rating: float
    is_open: bool
    matching_dishes: int
    min_price: int
    eta_minutes: int


class RestaurantSearchResult(BaseModel):

    restaurants: list[MCPRestaurant]
    total: int
    page: int
    limit: int


class MCPDish(BaseModel):

    dish_id: str
    restaurant_id: str
    name: str
    veg_type: VegType
    jain_friendly: bool
    allergens: list[Allergen]
    price: int
    spice_level: int
    rating: float
    eta_minutes: int


class MenuResult(BaseModel):

    restaurant_id: str
    restaurant_name: str
    dishes: list[MCPDish]
    total: int
    page: int
    limit: int
