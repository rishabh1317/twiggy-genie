
from fastapi import APIRouter, Depends, Query

from sqlalchemy.orm import Session

from backend.database import get_db
from backend.dependencies import get_current_user
from backend.models import User

from backend.schemas.order import (
    PreviewOrderResponse,
    ApproveOrderRequest,
    ApprovalResponse,
    PlaceOrderRequest,
    OrderResponse,
    TrackOrderResponse
)

from backend.services.order import (
    preview_order,
    approve_order,
    place_order,
    get_order,
    list_orders,
    track_order,
    cancel_order
)


router = APIRouter(
    prefix="/api/orders",
    tags=["Orders"]
)


@router.post(
    "/preview",
    response_model=PreviewOrderResponse
)
def preview_endpoint(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return preview_order(db, current_user)


@router.post(
    "/approve",
    response_model=ApprovalResponse
)
def approve_endpoint(
    request: ApproveOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return approve_order(
        db,
        current_user,
        request.confirmation_id
    )


@router.post(
    "/approve-extra",
    response_model=ApprovalResponse
)
def approve_extra_endpoint(
    request: ApproveOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return approve_order(
        db,
        current_user,
        request.confirmation_id,
        extra=True
    )


@router.post(
    "/place",
    response_model=OrderResponse,
    status_code=201
)
def place_endpoint(
    request: PlaceOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return place_order(
        db,
        current_user,
        request.confirmation_id
    )


@router.get(
    "",
    response_model=list[OrderResponse]
)
def history_endpoint(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return list_orders(
        db,
        current_user,
        page,
        limit
    )


@router.get(
    "/{order_id}",
    response_model=OrderResponse
)
def order_endpoint(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_order(
        db,
        current_user,
        order_id
    )


@router.get(
    "/{order_id}/track",
    response_model=TrackOrderResponse
)
def track_endpoint(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return track_order(
        db,
        current_user,
        order_id
    )


@router.post(
    "/{order_id}/cancel",
    response_model=OrderResponse
)
def cancel_endpoint(
    order_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return cancel_order(
        db,
        current_user,
        order_id
    )
