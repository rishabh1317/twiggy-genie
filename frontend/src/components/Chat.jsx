
import {useState,useRef,useEffect} from "react";
import {streamChat} from "../services/stream";
import ToolTrace from "./ToolTrace";

export default function Chat({
    token,
    onCartChange,
    onPreview
}){

    const [messages,setMessages]=useState([]);
    const [input,setInput]=useState("");
    const [conversationId,setConversationId]=useState(null);
    const [loading,setLoading]=useState(false);
    const [error,setError]=useState("");

    const bottomRef=useRef(null);
    const abortRef=useRef(null);

    useEffect(()=>{
        bottomRef.current?.scrollIntoView({
            behavior:"smooth"
        });
    },[messages]);

    useEffect(()=>{
        return ()=>abortRef.current?.abort();
    },[]);

    function updateMessage(id,updater){

        setMessages(old=>old.map(message=>
            message.id===id
            ?updater(message)
            :message
        ));
    }

    async function sendMessage(e){

        e.preventDefault();

        const text=input.trim();

        if(!text||loading){
            return;
        }

        const userId=crypto.randomUUID();
        const assistantId=crypto.randomUUID();

        setMessages(old=>[
            ...old,
            {
                id:userId,
                role:"user",
                text
            },
            {
                id:assistantId,
                role:"assistant",
                text:"",
                tools:[]
            }
        ]);

        setInput("");
        setLoading(true);
        setError("");

        const controller=new AbortController();
        abortRef.current=controller;

        try{

            await streamChat(
                token,
                text,
                conversationId,
                event=>{

                    if(event.type==="conversation"){
                        setConversationId(event.conversation_id);
                    }

                    if(event.type==="tool_start"){

                        updateMessage(assistantId,m=>({
                            ...m,
                            tools:[
                                ...m.tools,
                                {
                                    name:event.name,
                                    status:"running"
                                }
                            ]
                        }));
                    }

                    if(event.type==="tool_end"){

                        updateMessage(assistantId,m=>({

                            ...m,

                            tools:m.tools.map(tool=>
                                tool.name===event.name&&
                                tool.status==="running"
                                ?{
                                    ...tool,
                                    status:event.success
                                        ?"success":"failed",
                                    duration_ms:event.duration_ms
                                }
                                :tool
                            )
                        }));

                        if(["add_to_cart","place_order",
                            "cancel_order"].includes(event.name)){
                            onCartChange();
                        }
                    }

                    if(event.type==="message"){

                        updateMessage(assistantId,m=>({
                            ...m,
                            text:event.text
                        }));
                    }

                    if(event.type==="text_delta"){

                        updateMessage(assistantId,m=>({
                            ...m,
                            text:m.text+event.text
                        }));
                    }

                    if(event.type==="checkout_preview"){
                        onPreview(event.data);
                    }

                    if(event.type==="metrics"){

                        updateMessage(assistantId,m=>({
                            ...m,
                            metrics:event
                        }));
                    }

                    if(event.type==="error"){
                        setError(event.message);
                    }

                },
                controller.signal
            );

        }catch(err){

            if(err.name!=="AbortError"){
                setError(err.message);
            }

        }finally{

            setLoading(false);
            onCartChange();
        }
    }

    return (

        <section className="flex flex-col h-full min-h-0">

            <div className="flex-1 overflow-y-auto p-5 space-y-5">

                {!messages.length&&(
                    <div className="text-center py-16">

                        <h2 className="text-3xl font-bold">
                            What are you craving?
                        </h2>

                        <p className="text-gray-500 mt-3">
                            Find food, manage your cart and order with Genie.
                        </p>

                    </div>
                )}

                {messages.map(message=>(

                    <div
                        key={message.id}
                        className={
                            message.role==="user"
                            ?"flex justify-end"
                            :"flex justify-start"
                        }
                    >

                        <div className={
                            message.role==="user"
                            ?"bg-green-600 text-white p-4 rounded-xl max-w-[85%]"
                            :"bg-white border p-4 rounded-xl max-w-[95%] space-y-3"
                        }>

                            {message.role==="assistant"&&(
                                <ToolTrace tools={message.tools}/>
                            )}

                            <p className="whitespace-pre-wrap">
                                {message.text}
                            </p>

                            {message.metrics&&(
                                <p className="text-xs text-gray-400">
                                    {message.metrics.tool_calls} tools ·
                                    {" "}
                                    {(message.metrics.latency_ms/1000).toFixed(1)}s
                                </p>
                            )}

                        </div>

                    </div>
                ))}

                {loading&&(
                    <p className="text-gray-500 text-sm">
                        Genie is working...
                    </p>
                )}

                {error&&(
                    <p className="text-red-600">{error}</p>
                )}

                <div ref={bottomRef}/>

            </div>

            <form
                onSubmit={sendMessage}
                className="flex gap-2 border-t bg-white p-4"
            >

                <input
                    value={input}
                    onChange={e=>setInput(e.target.value)}
                    placeholder="Ask Genie anything..."
                    className="flex-1 border rounded-lg p-3 min-w-0"
                />

                <button
                    disabled={loading}
                    className="bg-green-600 text-white px-5 rounded-lg disabled:opacity-50"
                >
                    Send
                </button>

                {loading&&(
                    <button
                        type="button"
                        onClick={()=>abortRef.current?.abort()}
                        className="border rounded-lg px-3"
                    >
                        Stop
                    </button>
                )}

            </form>

        </section>
    );
}
