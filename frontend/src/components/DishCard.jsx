import Icon from "./Icon";

export default function DishCard({item, controls, compact = false}) {
    const name = item.dish_name || item.name || "Menu item";
    const unitPrice = item.unit_price ?? item.price;
    const quantity = item.quantity ?? 1;
    const subtotal = item.subtotal ?? (
        Number.isFinite(unitPrice) ? unitPrice * quantity : null
    );
    const restaurant = item.restaurant_name;

    return (
        <article className={`dish-card${compact ? " dish-card-compact" : ""}`}>
            <div className="dish-card-art" aria-hidden="true">
                <span className="dish-card-plate"><Icon name="utensils" size={21} /></span>
            </div>
            <div className="dish-card-body">
                <div className="dish-card-heading">
                    <div className="dish-card-copy">
                        <h3>{name}</h3>
                        {restaurant && <p>{restaurant}</p>}
                    </div>
                    {controls}
                </div>
                <div className="dish-card-meta">
                    <span>{quantity > 1 ? `${quantity} × ` : ""}₹{unitPrice}</span>
                    {subtotal !== null && <strong>₹{subtotal}</strong>}
                </div>
            </div>
        </article>
    );
}
