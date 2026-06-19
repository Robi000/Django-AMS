import "@/pages/membership/MembershipPages.css";

const MembershipComingSoonPage = ({ title, description }) => {
    return (
        <section className="mem-page" aria-labelledby="mem-page-title">
            <div className="mem-panel">
                <p className="mem-kicker">Membership</p>
                <h1 id="mem-page-title">{title}</h1>
                <p>{description}</p>
            </div>
        </section>
    );
};

export default MembershipComingSoonPage;
