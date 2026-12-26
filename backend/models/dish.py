from sqlalchemy import Column, String, Integer, Float, Boolean, ForeignKey
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import relationship
from backend.database import Base

class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String, primary_key=True)

    restaurant_id = Column(
        String,
        ForeignKey("restaurants.id"),
        nullable=False,
        index=True
    )

    name = Column(String, nullable=False)
    veg_type = Column(String, nullable=False)
    jain_friendly = Column(Boolean, nullable=False)
    spice_level = Column(Integer, nullable=False)

    allergens = Column(ARRAY(String), nullable=False)

    price = Column(Integer, nullable=False)
    prep_minutes = Column(Integer, nullable=False)
    rating = Column(Float, nullable=False)

    restaurant = relationship(
        "Restaurant",
        back_populates="dishes"
    )
