import {useState} from "react";

import {login, signup} from "../services/api";
import Icon from "./Icon";

const cities = ["Delhi", "Mumbai", "Bengaluru", "Hyderabad", "Pune", "Chennai"];
const allergenOptions = [
    "peanut",
    "tree_nut",
    "dairy",
    "gluten",
    "soy",
    "egg",
    "shellfish"
];

function BrandMark() {
    return (
        <span className="brand-mark login-brand-mark">
            <Icon name="sparkle" size={23} />
        </span>
    );
}

export default function Login({onLogin}) {
    const [register, setRegister] = useState(false);
    const [name, setName] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [city, setCity] = useState("Delhi");
    const [address, setAddress] = useState("");
    const [diet, setDiet] = useState("veg");
    const [allergens, setAllergens] = useState([]);
    const [budget, setBudget] = useState(500);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    async function handleSubmit(event) {
        event.preventDefault();
        setLoading(true);
        setError("");

        try {
            if (register) {
                await signup({
                    name,
                    email,
                    password,
                    city,
                    address: address || null,
                    diet,
                    allergens,
                    budget: Number(budget)
                });
            }

            const data = await login(email, password);
            onLogin(data.access_token);
        } catch (requestError) {
            setError(requestError.message);
        } finally {
            setLoading(false);
        }
    }

    function toggleAllergen(allergen) {
        setAllergens((current) => (
            current.includes(allergen)
                ? current.filter((value) => value !== allergen)
                : [...current, allergen]
        ));
    }

    return (
        <main className="auth-page">
            <section className="auth-story">
                <div className="auth-story-top">
                    <BrandMark />
                    <span className="brand-wordmark">Twiggy <strong>Genie</strong></span>
                </div>
                <div className="auth-story-content">
                    <span className="auth-overline"><Icon name="sparkle" size={14} /> GOOD FOOD, A LITTLE EASIER</span>
                    <h1>Your next<br />great meal<br /><em>starts here.</em></h1>
                    <p>Tell Genie what you’re craving. Discover real dishes that fit your taste, your city, and your food preferences.</p>
                    <div className="auth-promise-list">
                        <span><Icon name="shield" size={16} /> Your food preferences matter</span>
                        <span><Icon name="receipt" size={16} /> Review every order before it’s placed</span>
                    </div>
                </div>
                <div className="auth-food-art" aria-hidden="true">
                    <div className="art-sun" />
                    <div className="art-plate">
                        <div className="art-plate-inner">
                            <span className="art-leaf art-leaf-one" />
                            <span className="art-leaf art-leaf-two" />
                            <span className="art-spark art-spark-one">✦</span>
                            <span className="art-spark art-spark-two">✦</span>
                            <span className="art-orbit" />
                        </div>
                    </div>
                    <span className="art-caption">A more thoughtful way to order</span>
                </div>
                <span className="auth-story-footer">Made for your kind of craving.</span>
            </section>

            <section className="auth-form-side">
                <div className="auth-mobile-brand">
                    <BrandMark />
                    <span className="brand-wordmark">Twiggy <strong>Genie</strong></span>
                </div>
                <form className="auth-card" onSubmit={handleSubmit}>
                    <div className="auth-card-heading">
                        <span className="auth-card-icon"><Icon name={register ? "user" : "sparkles"} size={20} /></span>
                        <div>
                            <p className="eyebrow">{register ? "MAKE IT YOURS" : "WELCOME BACK"}</p>
                            <h2>{register ? "Create your account" : "Sign in to Genie"}</h2>
                            <p>{register ? "Set up your profile for thoughtful picks." : "Your next favorite is just a message away."}</p>
                        </div>
                    </div>

                    {register && (
                        <label className="form-field">
                            <span>Your name</span>
                            <span className="input-shell">
                                <Icon name="user" size={17} />
                                <input
                                    autoComplete="name"
                                    maxLength="100"
                                    onChange={(event) => setName(event.target.value)}
                                    placeholder="How should we call you?"
                                    required
                                    value={name}
                                />
                            </span>
                        </label>
                    )}

                    <label className="form-field">
                        <span>Email address</span>
                        <span className="input-shell">
                            <Icon name="mail" size={17} />
                            <input
                                autoComplete="email"
                                onChange={(event) => setEmail(event.target.value)}
                                placeholder="you@example.com"
                                required
                                type="email"
                                value={email}
                            />
                        </span>
                    </label>

                    <label className="form-field">
                        <span>Password</span>
                        <span className="input-shell">
                            <Icon name="lock" size={17} />
                            <input
                                autoComplete={register ? "new-password" : "current-password"}
                                minLength={register ? 8 : 1}
                                maxLength="128"
                                onChange={(event) => setPassword(event.target.value)}
                                placeholder={register ? "At least 8 characters" : "Enter your password"}
                                required
                                type="password"
                                value={password}
                            />
                        </span>
                    </label>

                    {register && (
                        <div className="registration-preferences">
                            <div className="form-row">
                                <label className="form-field">
                                    <span>Your city</span>
                                    <select onChange={(event) => setCity(event.target.value)} value={city}>
                                        {cities.map((cityOption) => (
                                            <option key={cityOption} value={cityOption}>{cityOption}</option>
                                        ))}
                                    </select>
                                </label>
                                <label className="form-field">
                                    <span>Food preference</span>
                                    <select onChange={(event) => setDiet(event.target.value)} value={diet}>
                                        <option value="veg">Vegetarian</option>
                                        <option value="jain">Jain</option>
                                        <option value="eggetarian">Eggetarian</option>
                                        <option value="nonveg">No preference</option>
                                    </select>
                                </label>
                            </div>

                            <label className="form-field">
                                <span>Delivery address <small>Optional</small></span>
                                <span className="input-shell">
                                    <Icon name="pin" size={17} />
                                    <input
                                        autoComplete="street-address"
                                        maxLength="500"
                                        onChange={(event) => setAddress(event.target.value)}
                                        placeholder="Add later if you prefer"
                                        value={address}
                                    />
                                </span>
                            </label>

                            <fieldset className="allergen-fieldset">
                                <legend>Allergens to avoid <small>Select all that apply</small></legend>
                                <div className="allergen-options">
                                    {allergenOptions.map((allergen) => (
                                        <label className="allergen-option" key={allergen}>
                                            <input
                                                checked={allergens.includes(allergen)}
                                                onChange={() => toggleAllergen(allergen)}
                                                type="checkbox"
                                            />
                                            <span>{allergen.replaceAll("_", " ")}</span>
                                        </label>
                                    ))}
                                </div>
                            </fieldset>

                            <label className="form-field">
                                <span>Usual meal budget <small>₹</small></span>
                                <span className="input-shell">
                                    <span className="rupee-prefix">₹</span>
                                    <input
                                        min="1"
                                        onChange={(event) => setBudget(event.target.value)}
                                        required
                                        type="number"
                                        value={budget}
                                    />
                                </span>
                            </label>
                        </div>
                    )}

                    {error && (
                        <div className="form-error" role="alert">
                            <Icon name="warning" size={16} />
                            <span>{error}</span>
                        </div>
                    )}

                    <button className="auth-submit" disabled={loading} type="submit">
                        {loading ? <span className="button-spinner" /> : null}
                        {loading ? "One moment…" : register ? "Create my account" : "Sign in"}
                        {!loading && <Icon name="arrowUp" size={17} />}
                    </button>

                    <p className="auth-switch">
                        {register ? "Already have an account?" : "New to Twiggy Genie?"}
                        <button
                            onClick={() => {
                                setRegister((current) => !current);
                                setError("");
                            }}
                            type="button"
                        >
                            {register ? "Sign in" : "Create an account"}
                        </button>
                    </p>

                    <p className="auth-privacy">
                        <Icon name="shield" size={14} />
                        Your account and saved food preferences stay private.
                    </p>
                </form>
                <p className="auth-footnote">By continuing, you agree to order thoughtfully.</p>
            </section>
        </main>
    );
}
