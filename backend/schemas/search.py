from enum import Enum

from pydantic import (
    BaseModel,
    Field,
    ConfigDict,
    model_validator
)

from backend.enums import VegType, Allergen
from backend.schemas.dish import DishResponse
from backend.schemas.restaurant import RestaurantResponse


class SortBy(str, Enum):
    RATING = "rating"
    PRICE = "price"
    ETA = "eta"
    DISTANCE = "distance"


class SearchRequest(BaseModel):
    keyword: str | None = Field(
        default=None,
        max_length=100
    )

    cuisine: str | None = None

    veg_type: VegType | None = None

    jain_friendly: bool | None = None

    max_price: int | None = Field(default=None, ge=1)

    min_rating: float | None = Field(
        default=None, ge=0, le=5
    )

    min_spice: int | None = Field(
        default=None, ge=0, le=5
    )

    max_eta: int | None = Field(default=None, ge=1)

    exclude_allergens: list[Allergen] = Field(
        default_factory=list
    )

    lat: float | None = Field(
        default=None, ge=-90, le=90
    )

    lng: float | None = Field(
        default=None, ge=-180, le=180
    )

    sort_by: SortBy = SortBy.RATING

    page: int = Field(default=1, ge=1)

    limit: int = Field(default=20, ge=1, le=100)

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_coordinates(self):
        if (self.lat is None) != (self.lng is None):
            raise ValueError(
                "Provide both latitude and longitude"
            )

        return self


class SearchResult(BaseModel):
    dish: DishResponse
    restaurant: RestaurantResponse
    distance_km: float
    eta_minutes: int


class SearchResponse(BaseModel):
    total: int
    page: int
    limit: int
    total_pages: int
    location_source: str
    effective_budget: int
    results: list[SearchResult]
