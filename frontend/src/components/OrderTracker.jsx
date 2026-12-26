
import {useState,useEffect} from "react";
import {API_URL} from "../services/api";

const stages=[
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED"
];

export default function OrderTracker({token,orderId}){

    const [status,setStatus]=useState("PLACED");
    const [error,setError]=useState("");

    useEffect(()=>{

        if(!orderId){
            return;
        }

        const controller=new AbortController();

        setStatus("PLACED");
        setError("");

        async function connect(){

            try{

                const response=await fetch(
                    `${API_URL}/api/orders/${encodeURIComponent(orderId)}/stream`,
                    {
                        headers:{
                            Authorization:`Bearer ${token}`
                        },
                        signal:controller.signal
                    }
                );

                if(!response.ok||!response.body){
                    throw new Error("Tracking unavailable");
                }

                const reader=response.body.getReader();
                const decoder=new TextDecoder();

                let buffer="";

                try{

                    while(true){

                        const {done,value}=await reader.read();

                        if(done){
                            break;
                        }

                        buffer+=decoder.decode(value,{
                            stream:true
                        });

                        let boundary;

                        while((boundary=buffer.indexOf("\n\n"))!==-1){

                            const block=buffer.slice(0,boundary);

                            buffer=buffer.slice(boundary+2);

                            const line=block
                                .split("\n")
                                .find(x=>x.startsWith("data:"));

                            if(line){

                                const data=JSON.parse(
                                    line.slice(5).trim()
                                );

                                setStatus(data.status);
                            }
                        }
                    }

                }finally{

                    reader.releaseLock();
                }

            }catch(err){

                if(err.name!=="AbortError"){
                    setError(err.message);
                }
            }
        }

        connect();

        return ()=>controller.abort();

    },[orderId,token]);

    if(!orderId){
        return null;
    }

    const current=stages.indexOf(status);

    return (

        <div className="bg-white border rounded-xl p-5 space-y-3">

            <h2 className="font-bold text-xl">
                Track Order
            </h2>

            <p className="text-xs text-gray-500 break-all">
                {orderId}
            </p>

            {status==="CANCELLED"?(
                <p className="text-red-600">
                    Order cancelled
                </p>
            ):stages.map((stage,index)=>(

                <div
                    key={stage}
                    className={
                        index<=current
                        ?"text-green-600 font-medium"
                        :"text-gray-400"
                    }
                >
                    {index<=current?"✓":"○"}
                    {" "+stage.replaceAll("_"," ")}
                </div>

            ))}

            {error&&(
                <p className="text-red-600">{error}</p>
            )}

        </div>
    );
}
