import {useEffect, useState} from "react";

import {
    cancelOrder,
    getOrderTracking,
    getOrders
} from "../services/api";
import Icon from "./Icon";
import OrderTracker from "./OrderTracker";

const pageSize = 20;
const activeStatuses = new Set([
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY"
]);

const statusLabels = {
    PLACED: "Placed",
    ACCEPTED: "Accepted",
    PREPARING: "Preparing",
    OUT_FOR_DELIVERY: "On the way",
    DELIVERED: "Delivered",
    CANCELLED: "Cancelled"
};

function orderStatus(order) {
    return String(order.status || "").toUpperCase();
}

function formatDate(value) {
    const date = new Date(value);
    return Number.isNaN(date.getTime())
        ? "Date unavailable"
        : date.toLocaleString(undefined, {
            dateStyle: "medium",
            timeStyle: "short"
        });
}

function formatAmount(value) {
    return Number.isFinite(value) ? `₹${value}` : "Amount unavailable";
}

export default function OrderHistory({token, refreshSignal = 0}) {
    const [orders, setOrders] = useState([]);
    const [tracking, setTracking] = useState({});
    const [activeTracking, setActiveTracking] = useState(null);
    const [loading, setLoading] = useState(true);
    const [loadingMore, setLoadingMore] = useState(false);
    const [hasMore, setHasMore] = useState(false);
    const [page, setPage] = useState(1);
    const [error, setError] = useState("");
    const [actionError, setActionError] = useState("");
    const [pendingCancel, setPendingCancel] = useState(null);
    const [reloadSignal, setReloadSignal] = useState(0);

    useEffect(() => {
        let cancelled = false;

        getOrders(token, 1, pageSize)
            .then((result) => {
                if (cancelled) {
                    return;
                }

                setOrders(result);
                setPage(1);
                setHasMore(result.length === pageSize);
                setError("");
                setActionError("");
                setTracking({});
                setLoading(false);

                result.forEach((order) => {
                    if (!activeStatuses.has(orderStatus(order))) {
                        return;
                    }

                    setTracking((current) => ({
                        ...current,
                        [order.id]: {loading: true}
                    }));
                    getOrderTracking(token, order.id)
                        .then((info) => {
                            if (cancelled) {
                                return;
                            }
                            setTracking((current) => ({
                                ...current,
                                [order.id]: info
                            }));
                            setOrders((current) => current.map((item) => (
                                item.id === order.id
                                    ? {...item, status: info.status}
                                    : item
                            )));
                        })
                        .catch((requestError) => {
                            if (!cancelled) {
                                setTracking((current) => ({
                                    ...current,
                                    [order.id]: {error: requestError.message}
                                }));
                            }
                        });
                });
            })
            .catch((requestError) => {
                if (!cancelled) {
                    setError(requestError.message);
                    setLoading(false);
                }
            });

        return () => {
            cancelled = true;
        };
    }, [token, refreshSignal, reloadSignal]);

    async function loadMore() {
        if (loadingMore || !hasMore) {
            return;
        }

        const nextPage = page + 1;
        setLoadingMore(true);
        setError("");
        try {
            const result = await getOrders(token, nextPage, pageSize);
            setOrders((current) => {
                const knownIds = new Set(current.map((order) => order.id));
                return [...current, ...result.filter((order) => !knownIds.has(order.id))];
            });
            setPage(nextPage);
            setHasMore(result.length === pageSize);

            result.forEach((order) => {
                if (!activeStatuses.has(orderStatus(order))) {
                    return;
                }
                setTracking((current) => ({
                    ...current,
                    [order.id]: {loading: true}
                }));
                getOrderTracking(token, order.id)
                    .then((info) => {
                        setTracking((current) => ({...current, [order.id]: info}));
                        setOrders((current) => current.map((item) => (
                            item.id === order.id
                                ? {...item, status: info.status}
                                : item
                        )));
                    })
                    .catch((requestError) => {
                        setTracking((current) => ({
                            ...current,
                            [order.id]: {error: requestError.message}
                        }));
                    });
            });
        } catch (requestError) {
            setError(requestError.message);
        } finally {
            setLoadingMore(false);
        }
    }

    function reloadOrders() {
        setLoading(true);
        setError("");
        setActionError("");
        setReloadSignal((current) => current + 1);
    }

    async function handleCancel(order) {
        if (!window.confirm(`Cancel order ${order.id}?`)) {
            return;
        }

        setPendingCancel(order.id);
        setActionError("");
        try {
            const permission = await getOrderTracking(token, order.id);
            setTracking((current) => ({...current, [order.id]: permission}));
            if (!permission.can_cancel) {
                setActionError("This order can no longer be cancelled.");
                return;
            }

            const updated = await cancelOrder(token, order.id);
            setOrders((current) => current.map((item) => (
                item.id === order.id ? updated : item
            )));
            setTracking((current) => ({
                ...current,
                [order.id]: {...permission, status: updated.status, can_cancel: false}
            }));
            setActiveTracking((current) => current === order.id ? null : current);
        } catch (requestError) {
            setActionError(requestError.message);
            try {
                const latest = await getOrderTracking(token, order.id);
                setTracking((current) => ({...current, [order.id]: latest}));
            } catch {
                setTracking((current) => ({
                    ...current,
                    [order.id]: {error: "Cancellation availability could not be refreshed."}
                }));
            }
        } finally {
            setPendingCancel(null);
        }
    }

    function handleStatus(orderId, status) {
        setOrders((current) => current.map((order) => (
            order.id === orderId ? {...order, status} : order
        )));
        getOrderTracking(token, orderId)
            .then((info) => setTracking((current) => ({...current, [orderId]: info})))
            .catch((requestError) => setTracking((current) => ({
                ...current,
                [orderId]: {error: requestError.message}
            })));
    }

    return (
        <section className="orders-page" aria-labelledby="orders-heading">
            <header className="orders-page-header">
                <div>
                    <p className="eyebrow">YOUR TWIGGY GENIE ORDERS</p>
                    <h2 id="orders-heading">Order history</h2>
                    <p>Every order, with its latest status and live tracking.</p>
                </div>
                <button
                    className="icon-button orders-refresh"
                    disabled={loading}
                    onClick={reloadOrders}
                    type="button"
                >
                    <Icon name="clock" size={16} />
                    Refresh
                </button>
            </header>

            {actionError && (
                <p className="orders-error" role="alert">
                    <Icon name="warning" size={16} />
                    {actionError}
                </p>
            )}

            {loading && (
                <div className="orders-loading" role="status">
                    <span className="button-spinner" />
                    Loading your orders…
                </div>
            )}

            {!loading && error && (
                <div className="orders-empty-state">
                    <span className="empty-cart-art"><Icon name="warning" size={22} /></span>
                    <h3>We couldn’t load your orders.</h3>
                    <p>{error}</p>
                    <button
                        className="text-button"
                        onClick={reloadOrders}
                        type="button"
                    >
                        Try again
                    </button>
                </div>
            )}

            {!loading && !error && orders.length === 0 && (
                <div className="orders-empty-state">
                    <span className="empty-cart-art"><Icon name="receipt" size={22} /></span>
                    <h3>No orders yet</h3>
                    <p>Your confirmed orders will appear here.</p>
                </div>
            )}

            {!loading && !error && orders.length > 0 && (
                <div className="order-list">
                    {orders.map((order) => {
                        const status = orderStatus(order);
                        const info = tracking[order.id];
                        const canTrack = activeStatuses.has(status);
                        const trackingOpen = activeTracking === order.id;

                        return (
                            <article className="order-history-card" key={order.id}>
                                <header className="order-history-header">
                                    <div className="order-history-restaurant">
                                        <span className="order-restaurant-icon">
                                            <Icon name="utensils" size={18} />
                                        </span>
                                        <div>
                                            <h3>{order.restaurant_name}</h3>
                                            <p>{formatDate(order.created_at)}</p>
                                        </div>
                                    </div>
                                    <span className={`order-status status-${status.toLowerCase().replaceAll("_", "-")}`}>
                                        {statusLabels[status] || status || "Status unavailable"}
                                    </span>
                                </header>

                                <div className="order-history-id">
                                    <span>ORDER ID</span>
                                    <code>{order.id}</code>
                                </div>

                                <div className="order-history-items">
                                    {order.items.map((item) => (
                                        <div className="order-history-item" key={item.dish_id}>
                                            <span>
                                                <strong>{item.dish_name}</strong>
                                                <small>{item.quantity} × {formatAmount(item.unit_price)}</small>
                                            </span>
                                            <strong>{formatAmount(item.subtotal)}</strong>
                                        </div>
                                    ))}
                                </div>

                                <div className="order-history-footer">
                                    <span>Total <strong>{formatAmount(order.total_amount)}</strong></span>
                                    <div className="order-history-actions">
                                        {canTrack && (
                                            <button
                                                className="text-button"
                                                onClick={() => setActiveTracking(
                                                    trackingOpen ? null : order.id
                                                )}
                                                type="button"
                                            >
                                                <Icon name="truck" size={15} />
                                                {trackingOpen ? "Hide tracking" : "Track live"}
                                            </button>
                                        )}
                                        {info?.can_cancel === true && (
                                            <button
                                                className="text-button cancel-order-button"
                                                disabled={pendingCancel === order.id}
                                                onClick={() => handleCancel(order)}
                                                type="button"
                                            >
                                                {pendingCancel === order.id
                                                    ? "Checking…"
                                                    : "Cancel order"}
                                            </button>
                                        )}
                                    </div>
                                </div>

                                {info?.loading && (
                                    <p className="order-permission-note" role="status">
                                        Checking cancellation availability…
                                    </p>
                                )}
                                {info?.error && canTrack && (
                                    <p className="order-permission-note" role="status">
                                        Cancellation availability could not be verified.
                                    </p>
                                )}

                                {trackingOpen && canTrack && (
                                    <OrderTracker
                                        key={order.id}
                                        onStatus={(nextStatus) => handleStatus(order.id, nextStatus)}
                                        orderId={order.id}
                                        token={token}
                                    />
                                )}
                            </article>
                        );
                    })}
                    {hasMore && (
                        <button
                            className="orders-load-more"
                            disabled={loadingMore}
                            onClick={loadMore}
                            type="button"
                        >
                            {loadingMore ? "Loading…" : "Load more orders"}
                        </button>
                    )}
                </div>
            )}
        </section>
    );
}
