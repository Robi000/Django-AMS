import { getApprovalRequestId } from "@/services/admissionVotingService";

import AdmissionEmptyState from "./AdmissionEmptyState";
import AdmissionStatusBadge from "./AdmissionStatusBadge";

const RESOLVED_STATUSES = new Set(["approved", "active", "rejected"]);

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

const getVoteState = (application, votedRequestIds, blockedRequestIds) => {
    const approvalRequestId = getApprovalRequestId(application);

    if (!approvalRequestId) {
        return "No approval request";
    }

    if (votedRequestIds.has(approvalRequestId)) {
        return "Vote submitted";
    }

    if (blockedRequestIds.has(approvalRequestId)) {
        return "Voting closed";
    }

    if (RESOLVED_STATUSES.has(application?.status)) {
        return "Resolved";
    }

    return "Ready";
};

const AdmissionApplicationList = ({
    applications,
    blockedRequestIds,
    error,
    filtersActive,
    loading,
    onSelect,
    selectedApplicationId,
    votedRequestIds,
}) => {
    if (loading && applications.length === 0) {
        return (
            <section className="mem-vote-card" aria-live="polite">
                <p className="mem-vote-muted">Loading applications...</p>
            </section>
        );
    }

    if (error && applications.length === 0) {
        return (
            <section className="mem-vote-card">
                <p className="mem-vote-inline-error">{error}</p>
            </section>
        );
    }

    if (applications.length === 0) {
        return <AdmissionEmptyState filtersActive={filtersActive} />;
    }

    return (
        <section className="mem-vote-card" aria-labelledby="mem-vote-list-title">
            <div className="mem-vote-section-heading">
                <h2 id="mem-vote-list-title">Applications for review</h2>
                <p>
                    {loading
                        ? "Refreshing applications..."
                        : "Open an application to inspect details and cast a vote."}
                </p>
            </div>

            {error ? <p className="mem-vote-inline-error">{error}</p> : null}

            <div className="mem-vote-table-wrap">
                <table className="mem-vote-table">
                    <thead>
                        <tr>
                            <th scope="col">Applicant</th>
                            <th scope="col">Email</th>
                            <th scope="col">Membership Type</th>
                            <th scope="col">Status</th>
                            <th scope="col">Submitted At</th>
                            <th scope="col">Documents</th>
                            <th scope="col">Vote State</th>
                            <th scope="col">Action</th>
                        </tr>
                    </thead>
                    <tbody>
                        {applications.map((application) => (
                            <tr
                                className={
                                    selectedApplicationId === application.id
                                        ? "mem-vote-table-row-selected"
                                        : undefined
                                }
                                key={application.id}
                            >
                                <td>{getApplicantName(application)}</td>
                                <td>{getApplicantEmail(application) || "Not available"}</td>
                                <td>{getMembershipTypeLabel(application)}</td>
                                <td>
                                    <AdmissionStatusBadge status={application.status} />
                                </td>
                                <td>{formatDate(application.submitted_at)}</td>
                                <td>{getDocumentCount(application)}</td>
                                <td>
                                    <span className="mem-vote-state">
                                        {getVoteState(
                                            application,
                                            votedRequestIds,
                                            blockedRequestIds
                                        )}
                                    </span>
                                </td>
                                <td>
                                    <button
                                        className="mem-vote-button mem-vote-button-secondary"
                                        type="button"
                                        onClick={() => onSelect(application)}
                                    >
                                        View / Vote
                                    </button>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>

            <div className="mem-vote-card-list">
                {applications.map((application) => (
                    <article className="mem-vote-list-card" key={application.id}>
                        <div className="mem-vote-list-card-header">
                            <h3>{getApplicantName(application)}</h3>
                            <AdmissionStatusBadge status={application.status} />
                        </div>
                        <dl className="mem-vote-compact-details">
                            <div>
                                <dt>Email</dt>
                                <dd>{getApplicantEmail(application) || "Not available"}</dd>
                            </div>
                            <div>
                                <dt>Membership Type</dt>
                                <dd>{getMembershipTypeLabel(application)}</dd>
                            </div>
                            <div>
                                <dt>Submitted</dt>
                                <dd>{formatDate(application.submitted_at)}</dd>
                            </div>
                            <div>
                                <dt>Documents</dt>
                                <dd>{getDocumentCount(application)}</dd>
                            </div>
                            <div>
                                <dt>Vote State</dt>
                                <dd>
                                    {getVoteState(
                                        application,
                                        votedRequestIds,
                                        blockedRequestIds
                                    )}
                                </dd>
                            </div>
                        </dl>
                        <button
                            className="mem-vote-button mem-vote-button-secondary"
                            type="button"
                            onClick={() => onSelect(application)}
                        >
                            View / Vote
                        </button>
                    </article>
                ))}
            </div>
        </section>
    );
};

export default AdmissionApplicationList;
