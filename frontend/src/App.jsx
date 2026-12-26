import {useCallback, useEffect, useRef, useState} from "react";

import Cart from "./components/Cart";
import Chat from "./components/Chat";
import Checkout from "./components/Checkout";
import Icon from "./components/Icon";
import Login from "./components/Login";
import OrderTracker from "./components/OrderTracker";
import ProfileCard from "./components/ProfileCard";
import {apiRequest, getCart, getProfile} from "./services/api";

const dietLabels = {
    veg: "Vegetarian",
    jain: "Jain",
    eggetarian: "Eggetarian",
    nonveg: "No diet preference"
};

function BrandMark({small = false}) {
    return (
        <span className={`brand-mark${small ? " brand-mark-small" : ""}`}>
            <Icon name="sparkle" size={small ? 20 : 23} />
        </span>
    );
}

function Sidebar({cartCount, onNavigate, active}) {
    const navigation = [
        {id: "chat", label: "Genie", icon: "chat"},
        {id: "cart", label: "Your cart", icon: "cart"},
        {id: "orders", label: "Orders", icon: "truck"}
    ];

    return (
        <aside className="sidebar">
            <a className="sidebar-brand" href="#conversation" aria-label="Twiggy Genie home">
                <BrandMark />
            </a>
            <nav className="sidebar-nav" aria-label="Main navigation">
                {navigation.map((item) => (
                    <button
                        aria-current={active === item.id ? "page" : undefined}
                        className={`sidebar-link${active === item.id ? " is-active" : ""}`}
                        key={item.id}
                        onClick={() => onNavigate(item.id)}
                        type="button"
                    >
                        <span className="sidebar-icon-wrap">
                            <Icon name={item.icon} size={20} />
                            {item.id === "cart" && cartCount > 0 && (
                                <span className="sidebar-count">{cartCount}</span>
                            )}
                        </span>
                        <span>{item.label}</span>
                    </button>
                ))}
            </nav>
            <div className="sidebar-bottom">
                <span className="sidebar-availability" aria-label="Assistant online">
                    <span />
                </span>
                <span className="sidebar-bottom-label">Genie is here</span>
            </div>
        </aside>
    );
}

export default function App() {
    const [token, setToken] = useState(null);
    const [profile, setProfile] = useState(null);
    const [cart, setCart] = useState(null);
    const [cartLoaded, setCartLoaded] = useState(false);
    const [preview, setPreview] = useState(null);
    const [orderId, setOrderId] = useState(null);
    const [cartLoading, setCartLoading] = useState(false);
    const [previewLoading, setPreviewLoading] = useState(false);
    const [error, setError] = useState("");
    const [mobileView, setMobileView] = useState("chat");
    const [activeNavigation, setActiveNavigation] = useState("chat");
    const orderTrackerRef = useRef(null);

    const refreshCart = useCallback(async () => {
        if (!token) {
            return;
        }

        setCartLoading(true);
        try {
            setCart(await getCart(token));
            setCartLoaded(true);
        } catch (requestError) {
            setCartLoaded(true);
            setError(requestError.message);
        } finally {
            setCartLoading(false);
        }
    }, [token]);

    useEffect(() => {
        if (!token) {
            return undefined;
        }

        let cancelled = false;
        getProfile(token)
            .then((data) => {
                if (!cancelled) {
                    setProfile(data);
                }
            })
            .catch((requestError) => {
                if (!cancelled) {
                    setError(requestError.message);
                }
            });
        getCart(token)
            .then((data) => {
                if (!cancelled) {
                    setCart(data);
                    setCartLoaded(true);
                }
            })
            .catch((requestError) => {
                if (!cancelled) {
                    setCartLoaded(true);
                    setError(requestError.message);
                }
            });

        return () => {
            cancelled = true;
        };
    }, [token]);

    async function previewOrder() {
        setPreviewLoading(true);
        setError("");
        try {
            const data = await apiRequest(
                "/api/orders/preview",
                "POST",
                {},
                token
            );
            setPreview(data);
        } catch (requestError) {
            setError(requestError.message);
        } finally {
            setPreviewLoading(false);
        }
    }

    function handlePlaced(order) {
        setOrderId(order.order_id || order.id);
        setPreview(null);
        setMobileView("cart");
        refreshCart();
    }

    function logout() {
        setToken(null);
        setProfile(null);
        setCart(null);
        setCartLoaded(false);
        setPreview(null);
        setOrderId(null);
        setError("");
        setMobileView("chat");
        setActiveNavigation("chat");
    }

    function navigate(id) {
        setActiveNavigation(id);
        if (id === "chat") {
            setMobileView("chat");
            document.getElementById("conversation")?.scrollIntoView({
                behavior: "smooth",
                block: "start"
            });
            return;
        }

        setMobileView("cart");
        if (id === "orders") {
            window.setTimeout(() => {
                orderTrackerRef.current?.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });
            }, 0);
        }
    }

    if (!token) {
        return <Login onLogin={setToken} />;
    }

    const cartCount = cart?.total_items || 0;
    const profileLabel = [
        profile?.city,
        dietLabels[profile?.diet] || profile?.diet
    ].filter(Boolean).join(" · ");

    return (
        <div className={`app-shell mobile-${mobileView}`}>
            <Sidebar
                active={activeNavigation}
                cartCount={cartCount}
                onNavigate={navigate}
            />

            <div className="app-content">
                <header className="topbar">
                    <div className="topbar-brand-mobile">
                        <BrandMark small />
                        <span>Twiggy <strong>Genie</strong></span>
                    </div>
                    <div className="topbar-title">
                        <span className="topbar-kicker">YOUR PERSONAL FOOD CONCIERGE</span>
                        <h1>Good food, found together.</h1>
                    </div>
                    <div className="topbar-actions">
                        <div className="topbar-profile">
                            <span className="avatar avatar-small">
                                {(profile?.name || "G").slice(0, 1).toUpperCase()}
                            </span>
                            <span>
                                <strong>{profile?.name || "Guest"}</strong>
                                <small>{profileLabel}</small>
                            </span>
                        </div>
                        <button className="icon-button logout-button" onClick={logout} type="button">
                            <Icon name="logout" size={18} />
                            <span>Log out</span>
                        </button>
                    </div>
                </header>

                {error && (
                    <div className="app-alert" role="alert">
                        <Icon name="warning" size={18} />
                        <span>{error}</span>
                        <button
                            aria-label="Dismiss error"
                            className="alert-dismiss"
                            onClick={() => setError("")}
                            type="button"
                        >
                            <Icon name="close" size={17} />
                        </button>
                    </div>
                )}

                <div className="workspace">
                    <main className="chat-pane" id="conversation">
                        <Chat
                            key={token}
                            onCartChange={refreshCart}
                            onPreview={setPreview}
                            profile={profile}
                            token={token}
                        />
                    </main>

                    <aside className="commerce-panel" aria-label="Order details">
                        <div className="commerce-panel-scroll">
                            <Cart
                                cart={cart}
                                loading={cartLoading || !cartLoaded}
                                onCartChange={refreshCart}
                                onCheckout={previewOrder}
                                previewLoading={previewLoading}
                                token={token}
                            />
                            <div ref={orderTrackerRef} id="order-tracker">
                                <OrderTracker key={orderId || "no-order"} orderId={orderId} token={token} />
                            </div>
                            <ProfileCard profile={profile} />
                            <p className="panel-footnote">
                                <Icon name="shield" size={14} />
                                Your food preferences are applied to every search.
                            </p>
                        </div>
                    </aside>
                </div>
            </div>

            <nav className="mobile-tabs" aria-label="Mobile navigation">
                <button
                    aria-current={mobileView === "chat" ? "page" : undefined}
                    className={mobileView === "chat" ? "is-active" : ""}
                    onClick={() => navigate("chat")}
                    type="button"
                >
                    <Icon name="chat" size={20} />
                    <span>Genie</span>
                </button>
                <button
                    aria-current={mobileView === "cart" ? "page" : undefined}
                    className={mobileView === "cart" ? "is-active" : ""}
                    onClick={() => navigate("cart")}
                    type="button"
                >
                    <span className="mobile-cart-icon">
                        <Icon name="cart" size={20} />
                        {cartCount > 0 && <span>{cartCount}</span>}
                    </span>
                    <span>Cart & orders</span>
                </button>
            </nav>

            {preview && (
                <Checkout
                    key={preview.confirmation_id}
                    onClose={() => setPreview(null)}
                    onPlaced={handlePlaced}
                    preview={preview}
                    token={token}
                />
            )}
        </div>
    );
}
