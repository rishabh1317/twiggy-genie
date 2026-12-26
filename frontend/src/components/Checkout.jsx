import {useState} from "react";
import {apiRequest} from "../services/api";

export default function Checkout({
    token,
    preview,
    onClose,
    onPlaced
}){

    const [loading,setLoading]=useState(false);
    const [additional,setAdditional]=useState(false);
    const [error,setError]=useState("");

    const cart=preview?.cart;
    const items=cart?.items||[];
    const total=cart?.total_amount;

    const validPreview=(
        Boolean(preview?.confirmation_id)
        && Number.isFinite(total)
        && total>0
        && items.length>0
    );

    
async function confirmOrder(){

    if(loading||!validPreview){
        return;
    }

    if(Date.now()>=Date.parse(preview.expires_at)){
        setError("Order preview expired. Please create a new preview.");
        return;
    }

    setLoading(true);
    setError("");

    try{

        const body={
            confirmation_id:preview.confirmation_id
        };

        const endpoint=additional
            ?"/api/orders/approve-extra"
            :"/api/orders/approve";

        const approval=await apiRequest(
            endpoint,
            "POST",
            body,
            token
        );

        if(approval.extra_confirmation_required
            && !approval.ready_to_place){

            setAdditional(true);
            return;
        }

        if(approval.ready_to_place!==true){

            setError("Order is not ready to place.");
            return;
        }

        const order=await apiRequest(
            "/api/orders/place",
            "POST",
            body,
            token
        );

        onPlaced(order);

    }catch(err){

        setError(err.message);

    }finally{

        setLoading(false);
    }
}


    return (

        <div className="fixed inset-0 z-50 bg-black/40 flex items-center justify-center p-4">

            <div className="bg-white rounded-xl p-6 w-full max-w-md space-y-4 max-h-[90vh] overflow-y-auto">

                <h2 className="text-2xl font-bold">
                    Confirm Your Order
                </h2>

                {items.map(item=>(
                    <div
                        key={item.dish_id}
                        className="flex justify-between border-b pb-3"
                    >
                        <div>
                            <p className="font-medium">
                                {item.dish_name}
                            </p>

                            <p className="text-sm text-gray-500">
                                Quantity: {item.quantity}
                            </p>

                            <p className="text-sm text-gray-500">
                                ₹{item.unit_price} per item
                            </p>
                        </div>

                        <span className="font-medium">
                            ₹{item.subtotal}
                        </span>
                    </div>
                ))}

                <p>
                    <strong>Address: </strong>
                    {preview.delivery_address}
                </p>

                <p>
                    <strong>ETA: </strong>
                    {preview.eta_minutes} minutes
                </p>

                <div className="border-t pt-3 flex justify-between font-bold text-lg">

                    <span>Total</span>

                    <span>
                        {validPreview?`₹${total}`:"Unavailable"}
                    </span>

                </div>

                {preview.requires_extra_confirmation
                    && !additional&&(
                    <p className="bg-orange-100 text-orange-800 p-3 rounded-lg">
                        Orders above ₹2000 require two confirmations.
                    </p>
                )}

                {additional&&(
                    <p className="bg-orange-100 text-orange-800 p-3 rounded-lg">
                        This order requires additional confirmation.
                        Please confirm the amount again.
                    </p>
                )}

                {!validPreview&&(
                    <p className="text-red-600">
                        Invalid order preview. Please cancel
                        and generate a new preview.
                    </p>
                )}

                {error&&(
                    <p className="text-red-600">
                        {error}
                    </p>
                )}

                <button
                    disabled={loading||!validPreview}
                    onClick={confirmOrder}
                    className="w-full bg-green-600 text-white rounded-lg p-3 disabled:opacity-50"
                >
                    {loading
                        ?"Processing..."
                        :!validPreview
                        ?"Confirmation unavailable"
                        :additional
                        ?`Confirm ₹${total} again`
                        :`Confirm ₹${total} order`}
                </button>

                <button
                    disabled={loading}
                    onClick={onClose}
                    className="w-full border rounded-lg p-3"
                >
                    Cancel
                </button>

            </div>

        </div>
    );
}
