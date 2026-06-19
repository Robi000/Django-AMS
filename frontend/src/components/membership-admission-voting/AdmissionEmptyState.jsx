const AdmissionEmptyState = ({ filtersActive }) => {
    return (
        <section className="mem-vote-empty" aria-live="polite">
            <h2 className="mem-vote-empty-title">No applications found</h2>
            <p className="mem-vote-empty-text">
                {filtersActive
                    ? "No applications match the current filters."
                    : "No membership applications are available for admission voting."}
            </p>
        </section>
    );
};

export default AdmissionEmptyState;
