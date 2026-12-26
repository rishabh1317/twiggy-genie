from pydantic import BaseModel, ConfigDict

class RestaurantResponse(BaseModel):
    id: str
    name: str
    city: str
    cuisine: str
    lat: float
    lng: float
    rating: float
    open_hours: str
    is_open: bool
    price_band: int

    model_config = ConfigDict(from_attributes=True)
