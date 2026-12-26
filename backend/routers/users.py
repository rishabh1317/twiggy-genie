from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User
from backend.dependencies import get_current_user

from backend.schemas.user import (
    UserResponse,
    UserUpdateRequest
)

router = APIRouter(
    prefix="/api/users",
    tags=["Users"]
)


@router.get("/me", response_model=UserResponse)
def get_profile(
    current_user: User = Depends(get_current_user)
):
    return current_user


@router.patch("/me", response_model=UserResponse)
def update_profile(
    request: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    updates = request.model_dump(
        mode="json",
        exclude_unset=True
    )

    for key, value in updates.items():
        if value is None and key != "address":
            raise HTTPException(
                status_code=422,
                detail=f"{key} cannot be null"
            )

    for key, value in updates.items():
        setattr(current_user, key, value)

    db.commit()
    db.refresh(current_user)

    return current_user
