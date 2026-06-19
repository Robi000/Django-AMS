import { useEffect, useRef } from "react";

import {
    getApprovalRequestId,
} from "@/services/admissionVotingService";

import AdmissionStatusBadge from "./AdmissionStatusBadge";
import AdmissionVoteForm from "./AdmissionVoteForm";

const RESOLVED_STATUSES = new Set(["approved", "active", "rejected"]);

const formatDateTime = (value) => {
    if (!value) {
        return "Not available";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return value;
    }

    return new Intl.DateTimeFormat(undefined, {
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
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

const getApplicantEmail = (application) =>
    application?.applicant?.email ?? "Not available";

const getMembershipTypeLabel = (application) =>
    application?.membership_type_detail?.display_name ??
    application?.membership_type_detail?.label ??
    application?.membership_type_detail?.name ??
    application?.membership_type ??
    "Not available";

const getDocuments = (application) =>
    Array.isArray(application?.documents) ? application.documents : [];

const getDocumentTitle = (document) =>
    document?.title ??
    document?.document_type_label ??
    document?.document_type ??
    document?.file_name ??
    "Supporting document";

const getDocumentHref = (document) =>
    document?.file_url ?? document?.url ?? document?.file ?? null;

const getDisabledReason = (application, approvalRequestId, votedIds, blockedIds) => {
    if (!approvalRequestId) {
        return "No approval request is attached to this application yet.";
    }

    if (votedIds.has(approvalRequestId)) {
        return "You have already submitted a vote for this approval request.";
    }

    if (blockedIds.has(approvalRequestId)) {
        return "Voting is closed for this approval request.";
    }

    if (RESOLVED_STATUSES.has(application?.status)) {
        return "Resolved approval requests cannot be voted on.";
    }

    return "";
};

const DetailRow = ({ label, value }) => {
    if (value === null || value === undefined || value === "") {
        return null;
    }

    return (
        <div>
            <dt>{label}</dt>
            <dd>{value}</dd>
        </div>
    );
};

const AdmissionApplicationPopover = ({
    application,
    blockedRequestIds,
    detailError,
    detailLoading,
    hideVotingControls,
    onClose,
    onSubmitVote,
    submitting,
    votedRequestIds,
}) => {
    const panelRef = useRef(null);

    useEffect(() => {
        const handlePointerDown = (event) => {
            if (submitting) {
                return;
            }

            if (panelRef.current && !panelRef.current.contains(event.target)) {
                onClose();
            }
        };

        const handleKeyDown = (event) => {
            if (event.key === "Escape" && !submitting) {
                onClose();
            }
        };

        document.addEventListener("mousedown", handlePointerDown);
        document.addEventListener("keydown", handleKeyDown);

        return () => {
            document.removeEventListener("mousedown", handlePointerDown);
            document.removeEventListener("keydown", handleKeyDown);
        };
    }, [onClose, submitting]);

    if (!application) {
        return null;
    }

    const approvalRequestId = getApprovalRequestId(application);
    const documents = getDocuments(application);
    const disabledReason = getDisabledReason(
        application,
        approvalRequestId,
        votedRequestIds,
        blockedRequestIds
    );

    return (
        <div className="mem-vote-overlay" role="presentation">
            <section
                className="mem-vote-popover"
                role="dialog"
                aria-modal="true"
                aria-labelledby="mem-vote-popover-title"
                ref={panelRef}
            >
                <header className="mem-vote-popover-header">
                    <div>
                        <p className="mem-vote-kicker">Application detail</p>
                        <h2 id="mem-vote-popover-title">Admission Review</h2>
                    </div>
                    <button
                        className="mem-vote-close-button"
                        type="button"
                        aria-label="Close admission voting detail"
                        disabled={submitting}
                        onClick={onClose}
                    >
                        ×
                    </button>
                </header>

                {detailLoading ? (
                    <p className="mem-vote-muted">Loading application detail...</p>
                ) : null}

                {detailError ? (
                    <p className="mem-vote-inline-error">{detailError}</p>
                ) : null}

                <section className="mem-vote-detail-section">
                    <div className="mem-vote-detail-heading">
                        <h3>Applicant and application</h3>
                        <AdmissionStatusBadge status={application.status} />
                    </div>
                    <dl className="mem-vote-detail-grid">
                        <DetailRow
                            label="Applicant Name"
                            value={getApplicantName(application)}
                        />
                        <DetailRow
                            label="Applicant Email"
                            value={getApplicantEmail(application)}
                        />
                        <DetailRow
                            label="Membership Type"
                            value={getMembershipTypeLabel(application)}
                        />
                        <DetailRow
                            label="Application Status"
                            value={application.status ?? "Not available"}
                        />
                        <DetailRow
                            label="Submitted At"
                            value={formatDateTime(application.submitted_at)}
                        />
                        <DetailRow
                            label="Created At"
                            value={formatDateTime(application.created_at)}
                        />
                        <DetailRow
                            label="Updated At"
                            value={formatDateTime(application.updated_at)}
                        />
                        <DetailRow
                            label="Approval Request ID"
                            value={approvalRequestId ?? "Not attached"}
                        />
                    </dl>
                </section>

                <section className="mem-vote-detail-section">
                    <h3>Professional background</h3>
                    <p className="mem-vote-background">
                        {application.professional_background ||
                            "No professional background was provided."}
                    </p>
                </section>

                <section className="mem-vote-detail-section">
                    <h3>Documents</h3>
                    {documents.length > 0 ? (
                        <ul className="mem-vote-document-list">
                            {documents.map((document, index) => {
                                const href = getDocumentHref(document);

                                return (
                                    <li
                                        className="mem-vote-document-item"
                                        key={document?.id ?? href ?? index}
                                    >
                                        <div>
                                            <strong>{getDocumentTitle(document)}</strong>
                                            {document?.description ? (
                                                <p>{document.description}</p>
                                            ) : null}
                                        </div>
                                        {href ? (
                                            <a
                                                className="mem-vote-document-link"
                                                href={href}
                                                target="_blank"
                                                rel="noreferrer"
                                            >
                                                Open file
                                            </a>
                                        ) : null}
                                    </li>
                                );
                            })}
                        </ul>
                    ) : (
                        <p className="mem-vote-muted">
                            No supporting documents were attached.
                        </p>
                    )}
                </section>

                <AdmissionVoteForm
                    approvalRequestId={approvalRequestId}
                    disabledReason={disabledReason}
                    hideVotingControls={hideVotingControls}
                    onSubmit={onSubmitVote}
                    submitting={submitting}
                    voteSubmitted={
                        Boolean(approvalRequestId) &&
                        votedRequestIds.has(approvalRequestId)
                    }
                />
            </section>
        </div>
    );
};

export default AdmissionApplicationPopover;
