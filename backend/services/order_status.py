from datetime import datetime, timezone

from backend.enums import OrderStatus
from backend.models import Order


SECONDS_PER_SIMULATED_MINUTE = 5


def get_elapsed_minutes(order: Order):
    now = datetime.now(timezone.utc)

    elapsed_seconds = (
        now - order.created_at
    ).total_seconds()

    return max(
        0,
        int(
            elapsed_seconds
            / SECONDS_PER_SIMULATED_MINUTE
        )
    )


def get_simulation_duration(order: Order):
    return max(6, order.eta_minutes)


def calculate_order_status(order: Order):

    if order.status == OrderStatus.CANCELLED.value:
        return OrderStatus.CANCELLED

    if order.status == OrderStatus.DELIVERED.value:
        return OrderStatus.DELIVERED

    elapsed = get_elapsed_minutes(order)

    duration = get_simulation_duration(order)

    dispatch_time = max(
        4,
        int(duration * 0.65)
    )

    if elapsed >= duration:
        return OrderStatus.DELIVERED

    if elapsed >= dispatch_time:
        return OrderStatus.OUT_FOR_DELIVERY

    if elapsed >= 3:
        return OrderStatus.PREPARING

    if elapsed >= 1:
        return OrderStatus.ACCEPTED

    return OrderStatus.PLACED


def refresh_order_status(order: Order):

    status = calculate_order_status(order)

    order.status = status.value

    return status


def can_cancel_order(status: OrderStatus):

    return status in {
        OrderStatus.PLACED,
        OrderStatus.ACCEPTED
    }
