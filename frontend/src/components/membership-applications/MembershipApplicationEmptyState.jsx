const MembershipApplicationEmptyState = ({ isGovernanceUser }) => {
    return (
        <div className="mem-app-empty" role="status">
            <h3 className="mem-app-empty-title">No applications found</h3>
            <p className="mem-app-empty-text">
                {isGovernanceUser
                    ? "No membership applications found for the current filters."
                    : "You have not submitted a membership application yet. Choose a membership type and submit your application to begin."}
            </p>
        </div>
    );
};

export default MembershipApplicationEmptyState;
