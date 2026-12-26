
export default function Cart({cart,onCheckout,loading}){

    const items=cart?.items||[];

    const total=cart?.total_amount
        ??cart?.total
        ??0;

    return (

        <aside className="bg-white border rounded-xl p-5 space-y-4">

            <h2 className="text-xl font-bold">
                Your Cart
            </h2>

            {loading&&(
                <p className="text-gray-500 text-sm">
                    Updating cart...
                </p>
            )}

            {!items.length&&(
                <p className="text-gray-500">
                    Your cart is empty.
                </p>
            )}

            {items.map(item=>(

                <div
                    key={item.dish_id}
                    className="border-b pb-3"
                >

                    <p className="font-medium">
                        {item.name||item.dish_name||item.dish_id}
                    </p>

                    <div className="flex justify-between text-sm">

                        <span className="text-gray-500">
                            Quantity: {item.quantity}
                        </span>

                        <span>
                            ₹{item.subtotal
                                ??item.price*item.quantity}
                        </span>

                    </div>

                </div>
            ))}

            <div className="flex justify-between font-bold text-lg">

                <span>Total</span>

                <span>₹{total}</span>

            </div>

            <button
                disabled={!items.length||loading}
                onClick={onCheckout}
                className="w-full bg-green-600 text-white rounded-lg p-3 disabled:opacity-50"
            >
                Preview Order
            </button>

        </aside>
    );
}
