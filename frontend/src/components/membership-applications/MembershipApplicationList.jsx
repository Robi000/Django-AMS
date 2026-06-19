import MembershipApplicationEmptyState from "@/components/membership-applications/MembershipApplicationEmptyState";
import MembershipApplicationStatusBadge from "@/components/membership-applications/MembershipApplicationStatusBadge";
import { isMembershipApplicationLocked } from "@/utils/membershipApplicationStatus";

const formatDate = (value) => {
    if (!value) {
        return "Not submitted";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return value;
    }

    return new Intl.DateTimeFormat(undefined, {
        day: "2-digit",
        month: "short",
        year: "numeric",
    }).format(date);
};

const getApplicantName = (application) => {
    const applicant = application?.applicant;
    const firstName = applicant?.first_name ?? applicant?.profile?.first_name;
    const lastName = applicant?.last_name ?? applicant?.profile?.last_name;
    const fullName = [firstName, lastName].filter(Boolean).join(" ");

    return fullName || applicant?.email || "Applicant";
};

const getApplicantEmail = (application) => application?.applicant?.email ?? "";

const getMembershipTypeLabel = (application) =>
    application?.membership_type_detail?.display_name ??
    application?.membership_type_detail?.label ??
    application?.membership_type_detail?.name ??
    application?.membership_type ??
    "Not available";

const getDocumentCount = (application) =>
    Array.isArray(application?.documents) ? application.documents.length : 0;

const canMutate = (application) => !isMembershipApplicationLocked(application);

const MembershipApplicationList = ({
    applications,
    deletingId,
    error,
    isGovernanceUser,
    loading,
    onDelete,
    onSelect,
    selectedApplicationId,
}) => {
    if (loading && applications.length === 0) {
        return (
            <section className="mem-app-card" aria-live="polite">
                <p className="mem-app-muted">Loading membership applications...</p>
            </section>
        );
    }

    if (error && applications.length === 0) {
        return (
            <section className="mem-app-card">
                <p className="mem-app-inline-error">{error}</p>
            </section>
        );
    }

    if (applications.length === 0) {
        return <MembershipApplicationEmptyState isGovernanceUser={isGovernanceUser} />;
    }

    const listTitle = isGovernanceUser
        ? "Membership Applications"
        : "My Membership Applications";

    return (
        <section className="mem-app-card" aria-labelledby="mem-app-list-title">
            <div className="mem-app-section-heading">
                <h2 id="mem-app-list-title">{listTitle}</h2>
                <p>
                    {loading
                        ? "Refreshing applications..."
                        : "Select an application to inspect details and documents."}
                </p>
            </div>

            {error ? <p className="mem-app-inline-error">{error}</p> : null}

            <div className="mem-app-table-wrap">
                <table className="mem-app-table">
                    <thead>
                        <tr>
                            <th scope="col">Membership Type</th>
                            <th scope="col">Applicant</th>
                            <th scope="col">Status</th>
                            <th scope="col">Submitted At</th>
                            <th scope="col">Documents</th>
                            <th scope="col">Updated At</th>
                            <th scope="col">Actions</th>
                        </tr>
                    </thead>
                    <tbody>
                        {applications.map((application) => (
                            <tr
                                className={
                                    selectedApplicationId === application.id
                                        ? "mem-app-table-row-selected"
                                        : undefined
                                }
                                key={application.id}
                            >
                                <td>{getMembershipTypeLabel(application)}</td>
                                <td>
                                    {isGovernanceUser ? (
                                        <span className="mem-app-applicant-cell">
                                            <strong>{getApplicantName(application)}</strong>
                                            {getApplicantEmail(application) ? (
                                                <span>{getApplicantEmail(application)}</span>
                                            ) : null}
                                        </span>
                                    ) : (
                                        "You"
                                    )}
                                </td>
                                <td>
                                    <MembershipApplicationStatusBadge
                                        status={application.status}
                                    />
                                </td>
                                <td>{formatDate(application.submitted_at)}</td>
                                <td>{getDocumentCount(application)}</td>
                                <td>{formatDate(application.updated_at)}</td>
                                <td>
                                    <div className="mem-app-action-row">
                                        <button
                                            className="mem-app-text-button"
                                            type="button"
                                            onClick={() => onSelect(application, "view")}
                                        >
                                            View
                                        </button>
                                        <button
                                            className="mem-app-text-button"
                                            type="button"
                                            disabled={!canMutate(application)}
                                            onClick={() => onSelect(application, "edit")}
                                        >
                                            Edit
                                        </button>
                                        <button
                                            className="mem-app-text-button mem-app-danger-button"
                                            type="button"
                                            disabled={
                                                !canMutate(application) ||
                                                deletingId === application.id
                                            }
                                            onClick={() => onDelete(application)}
                                        >
                                            {deletingId === application.id
                                                ? "Deleting..."
                                                : "Delete"}
                                        </button>
                                    </div>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>

            <div className="mem-app-card-list">
                {applications.map((application) => (
                    <article className="mem-app-list-card" key={application.id}>
                        <div className="mem-app-list-card-header">
                            <h3>{getMembershipTypeLabel(application)}</h3>
                            <MembershipApplicationStatusBadge
                                status={application.status}
                            />
                        </div>
                        <dl className="mem-app-compact-details">
                            <div>
                                <dt>Applicant</dt>
                                <dd>
                                    {isGovernanceUser
                                        ? getApplicantName(application)
                                        : "You"}
                                </dd>
                            </div>
                            {isGovernanceUser && getApplicantEmail(application) ? (
                                <div>
                                    <dt>Email</dt>
                                    <dd>{getApplicantEmail(application)}</dd>
                                </div>
                            ) : null}
                            <div>
                                <dt>Submitted</dt>
                                <dd>{formatDate(application.submitted_at)}</dd>
                            </div>
                            <div>
                                <dt>Documents</dt>
                                <dd>{getDocumentCount(application)}</dd>
                            </div>
                        </dl>
                        <div className="mem-app-action-row">
                            <button
                                className="mem-app-secondary-button"
                                type="button"
                                onClick={() => onSelect(application, "view")}
                            >
                                View
                            </button>
                            <button
                                className="mem-app-secondary-button"
                                type="button"
                                disabled={!canMutate(application)}
                                onClick={() => onSelect(application, "edit")}
                            >
                                Edit
                            </button>
                            <button
                                className="mem-app-secondary-button mem-app-danger-button"
                                type="button"
                                disabled={
                                    !canMutate(application) ||
                                    deletingId === application.id
                                }
                                onClick={() => onDelete(application)}
                            >
                                {deletingId === application.id ? "Deleting..." : "Delete"}
                            </button>
                        </div>
                    </article>
                ))}
            </div>
        </section>
    );
};

export default MembershipApplicationList;
