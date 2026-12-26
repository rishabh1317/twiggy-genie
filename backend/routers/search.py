from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User
from backend.dependencies import get_current_user

from backend.schemas.search import (
    SearchRequest,
    SearchResponse
)

from backend.services.search import search_food


router = APIRouter(
    prefix="/api/search",
    tags=["Search"]
)


@router.post("/food", response_model=SearchResponse)
def search_food_endpoint(
    request: SearchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return search_food(
        db,
        current_user,
        request
    )
