const ComingSoonPage = ({ title, description }) => {
    return (
        <section className="dashboard-page" aria-labelledby="page-title">
            <div className="page-panel">
                <p className="page-kicker">Coming soon</p>
                <h1 id="page-title">{title}</h1>
                <p>{description}</p>
            </div>
        </section>
    );
};

export default ComingSoonPage;
