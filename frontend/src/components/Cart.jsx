import {useState} from "react";

import {
    addCartItem,
    clearCart,
    removeCartItem,
    setCartItemQuantity
} from "../services/api";
import DishCard from "./DishCard";
import Icon from "./Icon";

export default function Cart({
    cart,
    onCheckout,
    loading,
    previewLoading,
    onCartChange,
    token
}) {
    const [pendingDish, setPendingDish] = useState(null);
    const [clearing, setClearing] = useState(false);
    const [error, setError] = useState("");
    const items = cart?.items || [];
    const total = cart?.total_amount ?? cart?.total ?? 0;
    const budget = cart?.budget;
    const budgetPercent = budget > 0
        ? Math.min((total / budget) * 100, 100)
        : 0;

    async function updateQuantity(item, quantity) {
        setPendingDish(item.dish_id);
        setError("");
        try {
            if (quantity < 1) {
                await removeCartItem(token, item.dish_id);
            } else if (quantity === item.quantity + 1) {
                await addCartItem(token, item.dish_id, 1);
            } else {
                await setCartItemQuantity(token, item.dish_id, quantity);
            }
            await onCartChange();
        } catch (requestError) {
            setError(requestError.message);
        } finally {
            setPendingDish(null);
        }
    }

    async function emptyCart() {
        if (!window.confirm("Remove every item from your cart?")) {
            return;
        }

        setClearing(true);
        setError("");
        try {
            await clearCart(token);
            await onCartChange();
        } catch (requestError) {
            setError(requestError.message);
        } finally {
            setClearing(false);
        }
    }

    return (
        <section className="cart-card" aria-labelledby="cart-heading">
            <div className="cart-card-header">
                <div className="section-heading">
                    <span className="section-icon cart-section-icon">
                        <Icon name="cart" size={18} />
                    </span>
                    <div>
                        <p className="eyebrow">READY WHEN YOU ARE</p>
                        <h2 id="cart-heading">Your order</h2>
                    </div>
                </div>
                {items.length > 0 && (
                    <button
                        className="text-button"
                        disabled={clearing || Boolean(pendingDish)}
                        onClick={emptyCart}
                        type="button"
                    >
                        Clear
                    </button>
                )}
            </div>

            {error && (
                <p className="inline-error" role="alert">
                    <Icon name="warning" size={15} />
                    {error}
                </p>
            )}

            {loading && !items.length && (
                <div className="cart-skeleton" aria-label="Loading cart">
                    <span />
                    <span />
                </div>
            )}

            {!cart && !loading && (
                <div className="empty-cart cart-unavailable">
                    <span className="empty-cart-art"><Icon name="warning" size={22} /></span>
                    <h3>Your cart didn’t load.</h3>
                    <p>Check your connection and try again.</p>
                    <button className="text-button" onClick={onCartChange} type="button">
                        Try again
                    </button>
                </div>
            )}

            {cart && !items.length && !loading && (
                <div className="empty-cart">
                    <span className="empty-cart-art"><Icon name="utensils" size={23} /></span>
                    <h3>A little room for something lovely.</h3>
                    <p>Your picks will appear here as you chat with Genie.</p>
                </div>
            )}

            {items.length > 0 && (
                <>
                    <div className="cart-items" aria-live="polite">
                        {items.map((item) => {
                            const isPending = pendingDish === item.dish_id;
                            const controls = (
                                <div className="quantity-control" aria-label={`Quantity for ${item.dish_name}`}>
                                    <button
                                        aria-label={`Remove one ${item.dish_name}`}
                                        disabled={isPending || clearing}
                                        onClick={() => updateQuantity(item, item.quantity - 1)}
                                        type="button"
                                    >
                                        <Icon name="minus" size={14} />
                                    </button>
                                    <span aria-live="polite">{isPending ? "…" : item.quantity}</span>
                                    <button
                                        aria-label={`Add one ${item.dish_name}`}
                                        disabled={isPending || clearing}
                                        onClick={() => updateQuantity(item, item.quantity + 1)}
                                        type="button"
                                    >
                                        <Icon name="plus" size={14} />
                                    </button>
                                </div>
                            );

                            return (
                                <DishCard
                                    controls={controls}
                                    item={item}
                                    key={item.dish_id}
                                />
                            );
                        })}
                    </div>

                    {Number.isFinite(budget) && (
                        <div className={`budget-meter${cart.within_budget === false ? " is-over" : ""}`}>
                            <div className="budget-meter-label">
                                <span>Profile budget</span>
                                <strong>₹{total} <span>/ ₹{budget}</span></strong>
                            </div>
                            <div
                                aria-label={`${Math.round(budgetPercent)} percent of profile budget`}
                                className="budget-meter-track"
                                role="meter"
                                aria-valuemin="0"
                                aria-valuemax={budget}
                                aria-valuenow={Math.min(total, budget)}
                            >
                                <span style={{width: `${budgetPercent}%`}} />
                            </div>
                            {cart.within_budget === false && (
                                <p>Your order is above the budget saved to your profile.</p>
                            )}
                        </div>
                    )}

                    <div className="cart-total">
                        <div>
                            <span>Subtotal</span>
                            <small>Final details shown at checkout</small>
                        </div>
                        <strong>₹{total}</strong>
                    </div>

                    {cart.checkout_allowed === false && (
                        <p className="checkout-warning">
                            <Icon name="shield" size={16} />
                            Review the cart items before checkout.
                        </p>
                    )}

                    <button
                        className="checkout-button"
                        disabled={
                            !items.length
                            || loading
                            || previewLoading
                            || clearing
                            || cart.checkout_allowed === false
                        }
                        onClick={onCheckout}
                        type="button"
                    >
                        {previewLoading ? (
                            <span className="button-spinner" />
                        ) : (
                            <Icon name="lock" size={17} />
                        )}
                        {previewLoading ? "Preparing preview…" : "Preview secure checkout"}
                        {!previewLoading && <Icon name="arrowUp" size={16} className="checkout-arrow" />}
                    </button>
                    <p className="checkout-caption">
                        Nothing is placed until you review and confirm.
                    </p>
                </>
            )}
        </section>
    );
}
