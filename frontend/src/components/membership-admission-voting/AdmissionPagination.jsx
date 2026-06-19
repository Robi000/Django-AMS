const AdmissionPagination = ({ count, loading, onPageChange, page, pageSize }) => {
    const totalPages = Math.max(1, Math.ceil((count || 0) / pageSize));
    const start = count === 0 ? 0 : (page - 1) * pageSize + 1;
    const end = Math.min(count, page * pageSize);

    return (
        <nav className="mem-vote-pagination" aria-label="Admission voting pages">
            <p className="mem-vote-pagination-summary">
                Showing {start}-{end} of {count}
            </p>
            <div className="mem-vote-pagination-actions">
                <button
                    className="mem-vote-button mem-vote-button-secondary"
                    type="button"
                    disabled={loading || page <= 1}
                    onClick={() => onPageChange(page - 1)}
                >
                    Previous
                </button>
                <span className="mem-vote-pagination-page">
                    Page {page} of {totalPages}
                </span>
                <button
                    className="mem-vote-button mem-vote-button-secondary"
                    type="button"
                    disabled={loading || page >= totalPages}
                    onClick={() => onPageChange(page + 1)}
                >
                    Next
                </button>
            </div>
        </nav>
    );
};

export default AdmissionPagination;
