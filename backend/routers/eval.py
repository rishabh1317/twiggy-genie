import uuid
import secrets

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User

from backend.schemas.user import (
    EvalTokenRequest,
    EvalTokenResponse
)

from backend.services.security import (
    hash_password,
    create_access_token
)

router = APIRouter(
    prefix="/api/eval",
    tags=["Evaluation"]
)


@router.post("/token", response_model=EvalTokenResponse)
def create_eval_token(
    request: EvalTokenRequest,
    db: Session = Depends(get_db)
):
    unique_id = uuid.uuid4().hex

    user = User(
        name="Evaluation User",
        email=f"eval-{unique_id}@example.com",
        hashed_password=hash_password(
            secrets.token_urlsafe(32)
        ),
        city=request.city.value,
        diet=request.diet.value,
        allergens=[a.value for a in request.allergens],
        budget=request.budget,
        is_eval=True
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id)

    return {"token": token}
