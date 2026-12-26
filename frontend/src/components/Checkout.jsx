import {useEffect, useRef, useState} from "react";

import {apiRequest} from "../services/api";
import DishCard from "./DishCard";
import Icon from "./Icon";

export default function Checkout({token, preview, onClose, onPlaced}) {
    const [loading, setLoading] = useState(false);
    const [additional, setAdditional] = useState(false);
    const [error, setError] = useState("");
    const modalRef = useRef(null);
    const cart = preview?.cart;
    const items = cart?.items || [];
    const total = cart?.total_amount;
    const validPreview = (
        Boolean(preview?.confirmation_id)
        && Number.isFinite(total)
        && total > 0
        && items.length > 0
    );

    useEffect(() => {
        modalRef.current?.focus();
        function handleKeyDown(event) {
            if (event.key === "Escape" && !loading) {
                onClose();
            }
        }
        window.addEventListener("keydown", handleKeyDown);
        return () => window.removeEventListener("keydown", handleKeyDown);
    }, [loading, onClose]);

    async function confirmOrder() {
        if (loading || !validPreview) {
            return;
        }

        if (Date.now() >= Date.parse(preview.expires_at)) {
            setError("This preview has expired. Create a fresh preview to continue.");
            return;
        }

        setLoading(true);
        setError("");

        try {
            const body = {confirmation_id: preview.confirmation_id};
            const endpoint = additional
                ? "/api/orders/approve-extra"
                : "/api/orders/approve";
            const approval = await apiRequest(endpoint, "POST", body, token);

            if (approval.extra_confirmation_required && !approval.ready_to_place) {
                setAdditional(true);
                return;
            }

            if (approval.ready_to_place !== true) {
                setError("The order is not ready to place. Please review the preview.");
                return;
            }

            const order = await apiRequest("/api/orders/place", "POST", body, token);
            onPlaced(order);
        } catch (requestError) {
            setError(requestError.message);
        } finally {
            setLoading(false);
        }
    }

    return (
        <div
            className="modal-backdrop"
            onMouseDown={(event) => {
                if (event.target === event.currentTarget && !loading) {
                    onClose();
                }
            }}
        >
            <section
                aria-labelledby="checkout-title"
                aria-modal="true"
                className="checkout-modal"
                ref={modalRef}
                role="dialog"
                tabIndex="-1"
            >
                <header className="checkout-header">
                    <span className="checkout-header-icon"><Icon name="receipt" size={20} /></span>
                    <div>
                        <p className="eyebrow">ALMOST THERE</p>
                        <h2 id="checkout-title">
                            {additional ? "One more confirmation" : "Review your order"}
                        </h2>
                    </div>
                    <button
                        aria-label="Close checkout"
                        className="icon-button modal-close"
                        disabled={loading}
                        onClick={onClose}
                        type="button"
                    >
                        <Icon name="close" size={19} />
                    </button>
                </header>

                {additional && (
                    <div className="extra-confirmation-banner" role="status">
                        <span><Icon name="shield" size={18} /></span>
                        <div>
                            <strong>Please confirm the total again</strong>
                            <p>This order is above ₹2,000 and needs an additional approval.</p>
                        </div>
                    </div>
                )}

                {preview.requires_extra_confirmation && !additional && (
                    <div className="extra-confirmation-banner" role="note">
                        <span><Icon name="shield" size={18} /></span>
                        <div>
                            <strong>Two confirmations required</strong>
                            <p>This order is above ₹2,000. After your first confirmation, Genie will ask you to confirm the total once more.</p>
                        </div>
                    </div>
                )}

                <div className="checkout-details">
                    <div className="checkout-detail-card">
                        <span className="checkout-detail-icon"><Icon name="pin" size={17} /></span>
                        <div>
                            <span>DELIVERING TO</span>
                            <strong>{preview.delivery_address || "Address not available"}</strong>
                        </div>
                    </div>
                    <div className="checkout-detail-card">
                        <span className="checkout-detail-icon"><Icon name="clock" size={17} /></span>
                        <div>
                            <span>ESTIMATED DELIVERY</span>
                            <strong>{preview.eta_minutes} minutes</strong>
                        </div>
                    </div>
                </div>

                <div className="checkout-items-heading">
                    <h3>Order summary</h3>
                    <span>{cart?.total_items || items.reduce((count, item) => count + item.quantity, 0)} items</span>
                </div>
                <div className="checkout-items">
                    {items.map((item) => (
                        <DishCard compact item={item} key={item.dish_id} />
                    ))}
                </div>

                <div className="checkout-total">
                    <span>Order total</span>
                    <strong>{validPreview ? `₹${total}` : "Unavailable"}</strong>
                </div>
                <p className="checkout-total-note">
                    Final total from your current cart preview.
                </p>

                {!validPreview && (
                    <p className="checkout-error" role="alert">
                        <Icon name="warning" size={17} />
                        This preview is incomplete. Close it and create a new one.
                    </p>
                )}
                {error && (
                    <p className="checkout-error" role="alert">
                        <Icon name="warning" size={17} />
                        {error}
                    </p>
                )}

                <button
                    className="checkout-confirm-button"
                    disabled={loading || !validPreview}
                    onClick={confirmOrder}
                    type="button"
                >
                    {loading ? (
                        <span className="button-spinner" />
                    ) : (
                        <Icon name={additional ? "shield" : "check"} size={18} />
                    )}
                    {loading
                        ? "Confirming…"
                        : additional
                            ? `Confirm ₹${total} again`
                            : `Confirm order · ₹${total}`}
                </button>
                <p className="checkout-approval-note">
                    <Icon name="lock" size={13} />
                    Your order is placed only after you confirm.
                </p>
            </section>
        </div>
    );
}
