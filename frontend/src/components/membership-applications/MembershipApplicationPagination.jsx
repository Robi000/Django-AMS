const MembershipApplicationPagination = ({
    count,
    loading,
    onPageChange,
    page,
    pageSize,
}) => {
    const totalPages = Math.max(1, Math.ceil((count || 0) / pageSize));
    const startItem = count === 0 ? 0 : (page - 1) * pageSize + 1;
    const endItem = Math.min(count, page * pageSize);

    if (count <= pageSize) {
        return null;
    }

    return (
        <nav className="mem-app-pagination" aria-label="Application pagination">
            <p className="mem-app-pagination-summary">
                Showing {startItem}-{endItem} of {count}
            </p>
            <div className="mem-app-pagination-actions">
                <button
                    className="mem-app-secondary-button"
                    type="button"
                    disabled={loading || page <= 1}
                    onClick={() => onPageChange(page - 1)}
                >
                    Previous
                </button>
                <span className="mem-app-pagination-page">
                    Page {page} of {totalPages}
                </span>
                <button
                    className="mem-app-secondary-button"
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

export default MembershipApplicationPagination;
