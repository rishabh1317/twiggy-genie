import {API_URL} from "./api";

export async function streamChat(
    token,
    message,
    conversationId,
    onEvent,
    signal
){

    const response=await fetch(
        `${API_URL}/api/chat/stream`,
        {
            method:"POST",
            headers:{
                "Content-Type":"application/json",
                "Authorization":`Bearer ${token}`
            },
            body:JSON.stringify({
                message,
                conversation_id:conversationId
            }),
            signal
        }
    );

    if(!response.ok){
        throw new Error(`Chat failed: ${response.status}`);
    }

    if(!response.body){
        throw new Error("Streaming is unavailable");
    }

    const reader=response.body.getReader();
    const decoder=new TextDecoder();

    let buffer="";
    let completed=false;

    function processBuffer(){

        let boundary;

        while((boundary=buffer.indexOf("\n\n"))!==-1){

            const block=buffer.slice(0,boundary);

            buffer=buffer.slice(boundary+2);

            const data=block
                .split("\n")
                .filter(line=>line.startsWith("data:"))
                .map(line=>line.slice(5).trimStart())
                .join("\n");

            if(data){

                const event=JSON.parse(data);

                if(event.type==="done"){
                    completed=true;
                }

                onEvent(event);
            }
        }
    }

    try{

        while(true){

            const {done,value}=await reader.read();

            if(done){

                buffer+=decoder.decode();
                processBuffer();
                break;
            }

            buffer+=decoder.decode(value,{stream:true});

            processBuffer();
        }

        if(!completed){
            throw new Error(
                "Stream ended before completion. Check your cart before retrying."
            );
        }

    }finally{

        reader.releaseLock();
    }
}
