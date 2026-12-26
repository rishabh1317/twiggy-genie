import {useEffect, useRef, useState} from "react";

import {API_URL} from "../services/api";
import {getOrderTracking} from "../services/api";
import Icon from "./Icon";

const stages = [
    {id: "PLACED", title: "Order placed", detail: "Your order is in the queue", icon: "receipt"},
    {id: "ACCEPTED", title: "Accepted", detail: "The restaurant has received it", icon: "check"},
    {id: "PREPARING", title: "Preparing", detail: "Your food is being prepared", icon: "utensils"},
    {id: "OUT_FOR_DELIVERY", title: "On the way", detail: "Your order is out for delivery", icon: "truck"},
    {id: "DELIVERED", title: "Delivered", detail: "Enjoy your meal", icon: "checkCircle"}
];

export default function OrderTracker({token, orderId, onStatus}) {
    const [status, setStatus] = useState("PLACED");
    const [error, setError] = useState("");
    const [connecting, setConnecting] = useState(Boolean(orderId));
    const onStatusRef = useRef(onStatus);

    useEffect(() => {
        onStatusRef.current = onStatus;
    }, [onStatus]);

    useEffect(() => {
        if (!orderId) {
            return undefined;
        }

        const controller = new AbortController();

        async function connect() {
            try {
                const initial = await getOrderTracking(token, orderId);
                if (controller.signal.aborted) {
                    return;
                }
                setStatus(initial.status);
                onStatusRef.current?.(initial.status);
                if (["DELIVERED", "CANCELLED"].includes(initial.status)) {
                    return;
                }

                const response = await fetch(
                    `${API_URL}/api/orders/${encodeURIComponent(orderId)}/stream`,
                    {
                        headers: {Authorization: `Bearer ${token}`},
                        signal: controller.signal
                    }
                );

                if (!response.ok || !response.body) {
                    throw new Error("Live tracking is unavailable right now.");
                }

                const reader = response.body.getReader();
                const decoder = new TextDecoder();
                let buffer = "";

                try {
                    while (true) {
                        const {done, value} = await reader.read();
                        if (done) {
                            break;
                        }

                        buffer += decoder.decode(value, {stream: true});
                        let boundary;
                        while ((boundary = buffer.indexOf("\n\n")) !== -1) {
                            const block = buffer.slice(0, boundary);
                            buffer = buffer.slice(boundary + 2);
                            const line = block.split("\n").find((part) => part.startsWith("data:"));
                            if (line) {
                                const data = JSON.parse(line.slice(5).trim());
                                setStatus(data.status);
                                onStatusRef.current?.(data.status);
                                setConnecting(false);
                            }
                        }
                    }
                } finally {
                    reader.releaseLock();
                }
            } catch (requestError) {
                if (requestError.name !== "AbortError") {
                    setError(requestError.message);
                }
            } finally {
                setConnecting(false);
            }
        }

        connect();
        return () => controller.abort();
    }, [orderId, token]);

    if (!orderId) {
        return null;
    }

    const currentIndex = stages.findIndex((stage) => stage.id === status);
    const cancelled = status === "CANCELLED";
    const delivered = status === "DELIVERED";

    return (
        <section className="tracking-card" aria-labelledby="tracking-heading">
            <header className="tracking-header">
                <span className="section-icon tracking-section-icon"><Icon name="truck" size={18} /></span>
                <div>
                    <p className="eyebrow">YOUR ORDER, IN MOTION</p>
                    <h2 id="tracking-heading">Track your order</h2>
                </div>
                <span className={`tracking-live${connecting ? " is-connecting" : ""}`}>
                    <i />
                    {connecting ? "Connecting" : "Live"}
                </span>
            </header>

            <div className="tracking-order-id">
                <span>ORDER</span>
                <code>{orderId}</code>
            </div>

            {connecting && (
                <p className="tracking-connection" role="status">
                    <span className="button-spinner" />
                    Connecting to live order updates…
                </p>
            )}

            {cancelled ? (
                <div className="tracking-cancelled" role="status">
                    <span><Icon name="close" size={18} /></span>
                    <div>
                        <strong>Order cancelled</strong>
                        <p>This order will not be delivered.</p>
                    </div>
                </div>
            ) : (
                <ol className="tracking-timeline" aria-label="Delivery progress">
                    {stages.map((stage, index) => {
                        const complete = index < currentIndex || delivered;
                        const active = index === currentIndex && !delivered;
                        return (
                            <li
                                aria-current={active ? "step" : undefined}
                                className={`tracking-stage${complete ? " is-complete" : ""}${active ? " is-current" : ""}`}
                                key={stage.id}
                            >
                                <span className="tracking-stage-marker">
                                    <Icon name={complete ? "check" : stage.icon} size={15} />
                                </span>
                                <span className="tracking-stage-copy">
                                    <strong>{stage.title}</strong>
                                    <small>{stage.detail}</small>
                                </span>
                                {active && <span className="tracking-current-label">NOW</span>}
                            </li>
                        );
                    })}
                </ol>
            )}

            {error && (
                <p className="tracking-error" role="alert">
                    <Icon name="warning" size={15} />
                    {error}
                </p>
            )}
            <p className="tracking-demo-note">Status updates follow the order’s current tracking state.</p>
        </section>
    );
}
