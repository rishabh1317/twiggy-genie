from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import Dish
from backend.schemas import DishResponse

router = APIRouter(
    prefix="/api/dishes",
    tags=["Dishes"]
)

@router.get("/{dish_id}", response_model=DishResponse)
def get_dish(
    dish_id: str,
    db: Session = Depends(get_db)
):
    dish = db.get(Dish, dish_id)

    if dish is None:
        raise HTTPException(
            status_code=404,
            detail="Dish not found"
        )

    return dish
