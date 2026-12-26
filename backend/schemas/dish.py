from pydantic import BaseModel, ConfigDict, Field
from backend.enums import VegType, Allergen

class DishResponse(BaseModel):
    id: str
    restaurant_id: str
    name: str
    veg_type: VegType
    jain_friendly: bool
    spice_level: int = Field(ge=0, le=5)
    allergens: list[Allergen]
    price: int = Field(ge=0)
    prep_minutes: int = Field(ge=0)
    rating: float = Field(ge=0, le=5)

    model_config = ConfigDict(from_attributes=True)
