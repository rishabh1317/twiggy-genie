import Icon from "./Icon";

const dietLabels = {
    veg: "Vegetarian",
    jain: "Jain",
    eggetarian: "Eggetarian",
    nonveg: "No diet preference"
};

export default function ProfileCard({profile}) {
    if (!profile) {
        return null;
    }

    const allergens = profile.allergens || [];

    return (
        <section className="profile-card" aria-labelledby="profile-heading">
            <div className="section-heading">
                <span className="section-icon profile-section-icon">
                    <Icon name="shield" size={17} />
                </span>
                <div>
                    <p className="eyebrow">YOUR PREFERENCES</p>
                    <h2 id="profile-heading">Food profile</h2>
                </div>
            </div>
            <div className="profile-grid">
                <div className="profile-detail">
                    <span className="profile-detail-icon"><Icon name="pin" size={15} /></span>
                    <span>{profile.city}</span>
                </div>
                <div className="profile-detail">
                    <span className="profile-detail-icon"><Icon name="leaf" size={15} /></span>
                    <span>{dietLabels[profile.diet] || profile.diet}</span>
                </div>
                <div className="profile-detail">
                    <span className="profile-detail-icon"><Icon name="receipt" size={15} /></span>
                    <span>Budget ₹{profile.budget}</span>
                </div>
            </div>
            <div className="allergen-section">
                <p className="profile-caption">ALLERGENS TO AVOID</p>
                {allergens.length ? (
                    <div className="allergen-list">
                        {allergens.map((allergen) => (
                            <span className="allergen-chip" key={allergen}>
                                <Icon name="shield" size={12} />
                                {allergen.replaceAll("_", " ")}
                            </span>
                        ))}
                    </div>
                ) : (
                    <p className="no-allergens">No allergens saved to your profile</p>
                )}
            </div>
        </section>
    );
}
