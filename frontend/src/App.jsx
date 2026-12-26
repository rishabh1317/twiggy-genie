
import {useState,useEffect,useCallback} from "react";

import Login from "./components/Login";
import Chat from "./components/Chat";
import Cart from "./components/Cart";
import Checkout from "./components/Checkout";
import OrderTracker from "./components/OrderTracker";

import {
    apiRequest,
    getCart,
    getProfile
} from "./services/api";

export default function App(){

    const [token,setToken]=useState(null);
    const [profile,setProfile]=useState(null);
    const [cart,setCart]=useState(null);
    const [preview,setPreview]=useState(null);
    const [orderId,setOrderId]=useState(null);
    const [cartLoading,setCartLoading]=useState(false);
    const [error,setError]=useState("");

    const refreshCart=useCallback(async()=>{

        if(!token){
            return;
        }

        setCartLoading(true);

        try{

            const data=await getCart(token);

            setCart(data);

        }catch(err){

            setError(err.message);

        }finally{

            setCartLoading(false);
        }

    },[token]);

    useEffect(()=>{

        if(!token){
            return;
        }

        getProfile(token)
            .then(setProfile)
            .catch(err=>setError(err.message));

        refreshCart();

    },[token,refreshCart]);

    async function previewOrder(){

        try{

            const data=await apiRequest(
                "/api/orders/preview",
                "POST",
                {},
                token
            );

            setPreview(data);

        }catch(err){

            setError(err.message);
        }
    }

    function handlePlaced(order){

        setOrderId(order.order_id||order.id);

        setPreview(null);

        refreshCart();
    }

    function logout(){

        setToken(null);
        setProfile(null);
        setCart(null);
        setPreview(null);
        setOrderId(null);
        setError("");
    }

    if(!token){

        return <Login onLogin={setToken}/>;
    }

    return (

        <div className="h-dvh flex flex-col">

            <header className="bg-white border-b p-4 flex items-center justify-between">

                <div>

                    <h1 className="text-2xl font-bold text-green-700">
                        Twiggy Genie
                    </h1>

                    <p className="text-sm text-gray-500">
                        {profile?.city} · {profile?.diet}
                    </p>

                </div>

                <button
                    onClick={logout}
                    className="border rounded-lg px-4 py-2"
                >
                    Logout
                </button>

            </header>

            {error&&(
                <div className="bg-red-100 text-red-700 p-3">
                    {error}
                    <button
                        onClick={()=>setError("")}
                        className="ml-4"
                    >
                        Dismiss
                    </button>
                </div>
            )}

            <main className="flex-1 min-h-0 grid grid-cols-1 lg:grid-cols-3">

                <div className="lg:col-span-2 min-h-0">

                    <Chat
                        token={token}
                        onCartChange={refreshCart}
                        onPreview={setPreview}
                    />

                </div>

                <div className="p-4 overflow-y-auto space-y-4 border-l">

                    <Cart
                        cart={cart}
                        loading={cartLoading}
                        onCheckout={previewOrder}
                    />

                    <OrderTracker
                        token={token}
                        orderId={orderId}
                    />

                </div>

            </main>

            {preview&&(
                <Checkout
                    key={preview.confirmation_id}
                    token={token}
                    preview={preview}
                    onClose={()=>setPreview(null)}
                    onPlaced={handlePlaced}
                />
            )}

        </div>
    );
}
