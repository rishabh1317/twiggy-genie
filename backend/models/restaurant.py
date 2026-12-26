from sqlalchemy import Column, String, Integer, Float, Boolean, Text
from sqlalchemy.orm import relationship
from backend.database import Base

class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    city = Column(String, nullable=False, index=True)
    cuisine = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=False)

    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)

    rating = Column(Float, nullable=False)
    open_hours = Column(String, nullable=False)
    is_open = Column(Boolean, nullable=False)
    price_band = Column(Integer, nullable=False)

    dishes = relationship(
        "Dish",
        back_populates="restaurant"
    )
