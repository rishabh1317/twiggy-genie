
import {useState} from "react";
import {login,signup} from "../services/api";

export default function Login({onLogin}){

    const [register,setRegister]=useState(false);
    const [name,setName]=useState("");
    const [email,setEmail]=useState("");
    const [password,setPassword]=useState("");
    const [city,setCity]=useState("Delhi");
    const [address,setAddress]=useState("");
    const [diet,setDiet]=useState("veg");
    const [allergens,setAllergens]=useState([]);
    const [budget,setBudget]=useState(500);
    const [error,setError]=useState("");
    const [loading,setLoading]=useState(false);

    async function handleSubmit(e){

        e.preventDefault();
        setLoading(true);
        setError("");

        try{

            if(register){

                await signup({
                    name,
                    email,
                    password,
                    city,
                    address,
                    diet,
                    allergens,
                    budget:Number(budget)
                });
            }

            const data=await login(email,password);

            onLogin(data.access_token);

        }catch(err){

            setError(err.message);

        }finally{

            setLoading(false);
        }
    }

    return (
        <div className="min-h-screen flex items-center justify-center p-4">

            <form
                onSubmit={handleSubmit}
                className="bg-white p-8 rounded-2xl shadow w-full max-w-md space-y-4"
            >

                <h1 className="text-3xl font-bold text-green-700">
                    Twiggy Genie
                </h1>

                <h2 className="text-xl">
                    {register?"Create account":"Login"}
                </h2>

                {register&&(
                    <input
                        placeholder="Name"
                        value={name}
                        onChange={e=>setName(e.target.value)}
                        className="border rounded p-3 w-full"
                        required
                    />
                )}

                <input
                    type="email"
                    placeholder="Email"
                    value={email}
                    onChange={e=>setEmail(e.target.value)}
                    className="border rounded p-3 w-full"
                    required
                />

                <input
                    type="password"
                    placeholder="Password"
                    value={password}
                    onChange={e=>setPassword(e.target.value)}
                    className="border rounded p-3 w-full"
                    minLength={register?8:1}
                    required
                />

                {register&&(
                    <>
                        <select
                            value={city}
                            onChange={e=>setCity(e.target.value)}
                            className="border rounded p-3 w-full"
                        >
                            {["Delhi","Mumbai","Bengaluru",
                            "Hyderabad","Pune","Chennai"].map(c=>(
                                <option key={c}>{c}</option>
                            ))}
                        </select>

                        <input
                            placeholder="Delivery address"
                            value={address}
                            onChange={e=>setAddress(e.target.value)}
                            className="border rounded p-3 w-full"
                        />

                        <select
                            value={diet}
                            onChange={e=>setDiet(e.target.value)}
                            className="border rounded p-3 w-full"
                        >
                            <option value="veg">Vegetarian</option>
                            <option value="jain">Jain</option>
                            <option value="eggetarian">Eggetarian</option>
                            <option value="nonveg">Non-vegetarian</option>
                        </select>

                        <p className="font-medium">Allergens</p>

                        {["peanut","tree_nut","dairy","gluten",
                        "soy","egg","shellfish"].map(a=>(
                            <label key={a} className="block">
                                <input
                                    type="checkbox"
                                    checked={allergens.includes(a)}
                                    onChange={e=>setAllergens(old=>
                                        e.target.checked
                                        ?[...old,a]
                                        :old.filter(x=>x!==a)
                                    )}
                                />
                                {" "+a}
                            </label>
                        ))}

                        <label className="block font-medium">
                            Default budget (₹)
                        </label>

                        <input
                            type="number"
                            min="1"
                            value={budget}
                            onChange={e=>setBudget(e.target.value)}
                            className="border rounded p-3 w-full"
                            placeholder="Default budget"
                            required
                        />
                    </>
                )}

                {error&&(
                    <p className="text-red-600">{error}</p>
                )}

                <button
                    type="submit"
                    disabled={loading}
                    className="bg-green-600 text-white rounded-lg p-3 w-full disabled:opacity-50"
                >
                    {loading?"Please wait...":register?"Register":"Login"}
                </button>

                <button
                    type="button"
                    onClick={()=>{
                        setRegister(!register);
                        setError("");
                    }}
                    className="text-green-700"
                >
                    {register?"Already registered? Login":"Create an account"}
                </button>

            </form>
        </div>
    );
}
