const STATUS_OPTIONS = [
    { label: "All statuses", value: "all" },
    { label: "Applied", value: "applied" },
    { label: "Pending", value: "pending" },
    { label: "Under Review", value: "under_review" },
    { label: "Approved", value: "approved" },
    { label: "Rejected", value: "rejected" },
    { label: "Active", value: "active" },
];

const ORDERING_OPTIONS = [
    { label: "Newest submitted", value: "-submitted_at" },
    { label: "Oldest submitted", value: "submitted_at" },
    { label: "Newest created", value: "-created_at" },
    { label: "Oldest created", value: "created_at" },
    { label: "Status", value: "status" },
];

const AdmissionVotingFilters = ({
    disabled,
    filters,
    onClear,
    onFilterChange,
    onRefresh,
    refreshing,
    search,
}) => {
    return (
        <section className="mem-vote-card" aria-labelledby="mem-vote-filters-title">
            <div className="mem-vote-section-heading">
                <h2 id="mem-vote-filters-title">Search and filters</h2>
                <p>Filter the backend application list before opening a vote.</p>
            </div>

            <div className="mem-vote-filter-grid">
                <label className="mem-vote-field">
                    <span>Search</span>
                    <input
                        type="search"
                        value={search}
                        disabled={disabled}
                        onChange={(event) =>
                            onFilterChange("search", event.target.value)
                        }
                        placeholder="Search applicant, email, or background"
                    />
                </label>

                <label className="mem-vote-field">
                    <span>Status</span>
                    <select
                        value={filters.status}
                        disabled={disabled}
                        onChange={(event) =>
                            onFilterChange("status", event.target.value)
                        }
                    >
                        {STATUS_OPTIONS.map((option) => (
                            <option key={option.value} value={option.value}>
                                {option.label}
                            </option>
                        ))}
                    </select>
                </label>

                <label className="mem-vote-field">
                    <span>Ordering</span>
                    <select
                        value={filters.ordering}
                        disabled={disabled}
                        onChange={(event) =>
                            onFilterChange("ordering", event.target.value)
                        }
                    >
                        {ORDERING_OPTIONS.map((option) => (
                            <option key={option.value} value={option.value}>
                                {option.label}
                            </option>
                        ))}
                    </select>
                </label>

                <div className="mem-vote-filter-actions">
                    <button
                        className="mem-vote-button mem-vote-button-secondary"
                        type="button"
                        disabled={disabled}
                        onClick={onClear}
                    >
                        Clear
                    </button>
                    <button
                        className="mem-vote-button mem-vote-button-secondary"
                        type="button"
                        disabled={disabled || refreshing}
                        onClick={onRefresh}
                    >
                        {refreshing ? "Refreshing..." : "Refresh"}
                    </button>
                </div>
            </div>
        </section>
    );
};

export default AdmissionVotingFilters;
