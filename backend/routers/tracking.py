import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.encoders import jsonable_encoder

from backend.database import SessionLocal
from backend.dependencies import get_current_user
from backend.models.order import Order

router = APIRouter(
    prefix="/api/orders",
    tags=["Tracking"]
)


def read_order(user_id, order_id):

    with SessionLocal() as db:

        order = db.query(Order).filter(
            Order.id == order_id,
            Order.user_id == user_id
        ).first()

        if order is None:
            return None

        status = getattr(
            order.status,
            "value",
            order.status
        )

        return {
            "order_id": order.id,
            "status": status
        }


@router.get("/{order_id}/stream")
async def track_stream(
    order_id: str,
    current_user=Depends(get_current_user)
):

    user_id = current_user.id

    initial = await asyncio.to_thread(
        read_order,
        user_id,
        order_id
    )

    if initial is None:

        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    async def generate():

        previous_status = None

        for _ in range(600):

            order = await asyncio.to_thread(
                read_order,
                user_id,
                order_id
            )

            if order is None:
                break

            status = order["status"]

            if status != previous_status:

                data = json.dumps(
                    jsonable_encoder(order)
                )

                yield f"event: status\ndata: {data}\n\n"

                previous_status = status

            else:

                yield ": heartbeat\n\n"

            if status in {"DELIVERED", "CANCELLED"}:
                break

            await asyncio.sleep(2)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )
