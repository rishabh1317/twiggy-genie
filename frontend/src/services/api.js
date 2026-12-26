export const API_URL=import.meta.env.VITE_API_URL;

export async function apiRequest(
    path,
    method="GET",
    body=null,
    token=null
){

    const headers={
        "Content-Type":"application/json"
    };

    if(token){
        headers.Authorization=`Bearer ${token}`;
    }

    const response=await fetch(`${API_URL}${path}`,{
        method,
        headers,
        body:body===null?undefined:JSON.stringify(body)
    });

    const data=await response.json().catch(()=>null);

    if(!response.ok){
        throw new Error(
            typeof data?.detail==="string"
                ?data.detail
                :`Request failed: ${response.status}`
        );
    }

    return data;
}

export function login(email,password){
    return apiRequest(
        "/api/auth/login",
        "POST",
        {email,password}
    );
}

export function signup(profile){
    return apiRequest(
        "/api/auth/signup",
        "POST",
        profile
    );
}

export function getProfile(token){
    return apiRequest(
        "/api/users/me",
        "GET",
        null,
        token
    );
}

export function getCart(token){
    return apiRequest(
        "/api/cart",
        "GET",
        null,
        token
    );
}

export function trackOrder(token,orderId){
    return apiRequest(
        `/api/orders/${encodeURIComponent(orderId)}`,
        "GET",
        null,
        token
    );
}
