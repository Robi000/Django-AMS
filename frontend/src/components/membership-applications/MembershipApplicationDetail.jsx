import { useEffect, useState } from "react";

import MembershipApplicationDocuments from "@/components/membership-applications/MembershipApplicationDocuments";
import MembershipApplicationStatusBadge from "@/components/membership-applications/MembershipApplicationStatusBadge";
import {
    getMembershipApplicationLockMessage,
    isMembershipApplicationLocked,
} from "@/utils/membershipApplicationStatus";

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

const getApplicantEmail = (application) => application?.applicant?.email ?? "";

const getMembershipTypeLabel = (application) =>
    application?.membership_type_detail?.display_name ??
    application?.membership_type_detail?.label ??
    application?.membership_type_detail?.name ??
    application?.membership_type ??
    "Not available";

const formatLabel = (value) =>
    String(value ?? "Not available")
        .replace(/_/g, " ")
        .replace(/\b\w/g, (character) => character.toUpperCase());

const getVoterName = (vote) => {
    const voter = vote?.voter;
    const fullName = [voter?.first_name, voter?.last_name]
        .filter(Boolean)
        .join(" ");

    return fullName || voter?.email || formatLabel(vote?.committee_position);
};

const getReapplyMessage = (application) => {
    if (application?.status !== "rejected") {
        return "";
    }

    if (application?.can_reapply) {
        return "You may submit a new membership application now.";
    }

    if (application?.reapply_available_at) {
        return `You may reapply after ${formatDateTime(
            application.reapply_available_at
        )}.`;
    }

    return "You may reapply 15 days after the rejection decision.";
};

const ApprovalProgressSection = ({ application }) => {
    const votes = Array.isArray(application?.approval_votes)
        ? application.approval_votes
        : [];
    const voteCounts = application?.approval_vote_counts ?? {};
    const outcome = application?.approval_outcome;
    const reapplyMessage = getReapplyMessage(application);

    return (
        <section
            className="mem-app-approval-section"
            aria-labelledby="mem-app-approval-title"
        >
            <div className="mem-app-detail-subheader">
                <div>
                    <h3 id="mem-app-approval-title">Approval Progress</h3>
                    <p>
                        Track committee voting status, decision comments, and final
                        outcome.
                    </p>
                </div>
            </div>

            <dl className="mem-app-detail-grid">
                <div>
                    <dt>Approval Request ID</dt>
                    <dd>
                        {application?.approval_request_id ??
                            application?.approval_request ??
                            "Not attached"}
                    </dd>
                </div>
                <div>
                    <dt>Approval Status</dt>
                    <dd>{formatLabel(application?.approval_status)}</dd>
                </div>
                <div>
                    <dt>Votes</dt>
                    <dd>
                        Approve: {voteCounts.approve ?? 0} / Reject:{" "}
                        {voteCounts.reject ?? 0} / Abstain:{" "}
                        {voteCounts.abstain ?? 0}
                        {voteCounts.required ? (
                            <> / Required: {voteCounts.required}</>
                        ) : null}
                    </dd>
                </div>
                {outcome ? (
                    <>
                        <div>
                            <dt>Final Outcome</dt>
                            <dd>{formatLabel(outcome.final_status)}</dd>
                        </div>
                        <div>
                            <dt>Outcome Reason</dt>
                            <dd>{outcome.outcome_reason || "Not provided"}</dd>
                        </div>
                    </>
                ) : null}
                {reapplyMessage ? (
                    <div>
                        <dt>Reapplication</dt>
                        <dd>{reapplyMessage}</dd>
                    </div>
                ) : null}
            </dl>

            <div className="mem-app-vote-comments">
                <h4>Committee Comments</h4>
                {votes.length > 0 ? (
                    <ul>
                        {votes.map((vote) => (
                            <li key={vote.id}>
                                <div className="mem-app-vote-comment-header">
                                    <strong>{formatLabel(vote.decision)}</strong>
                                    <span>{getVoterName(vote)}</span>
                                    <time dateTime={vote.timestamp}>
                                        {formatDateTime(vote.timestamp)}
                                    </time>
                                </div>
                                <p>
                                    {vote.comments ||
                                        "No comment was added for this vote."}
                                </p>
                            </li>
                        ))}
                    </ul>
                ) : (
                    <p className="mem-app-muted">
                        No committee votes have been recorded yet.
                    </p>
                )}
            </div>
        </section>
    );
};

const MembershipApplicationDetail = ({
    application,
    deletingDocumentId,
    detailError,
    detailLoading,
    documents,
    documentsError,
    documentsLoading,
    editMode,
    onDeleteApplication,
    onDeleteDocument,
    onEditingChange,
    onUpdateApplication,
    onUploadDocument,
    saving,
    uploadingDocument,
}) => {
    const [editing, setEditing] = useState(false);
    const [professionalBackground, setProfessionalBackground] = useState("");
    const [fieldError, setFieldError] = useState("");

    useEffect(() => {
        setEditing(
            Boolean(
                editMode &&
                    application?.id &&
                    !isMembershipApplicationLocked(application)
            )
        );
        setProfessionalBackground(application?.professional_background ?? "");
        setFieldError("");
    }, [
        application?.id,
        application?.professional_background,
        application?.status,
        editMode,
    ]);

    useEffect(() => {
        onEditingChange(editing);
    }, [editing, onEditingChange]);

    if (detailLoading && !application) {
        return (
            <section className="mem-app-card" aria-live="polite">
                <p className="mem-app-muted">Loading application detail...</p>
            </section>
        );
    }

    if (detailError && !application) {
        return (
            <section className="mem-app-card">
                <p className="mem-app-inline-error">{detailError}</p>
            </section>
        );
    }

    if (!application) {
        return (
            <section className="mem-app-card mem-app-detail-placeholder">
                <h2>Selected Application Detail</h2>
                <p>Select an application from the list to view details and documents.</p>
            </section>
        );
    }

    const applicationLocked = isMembershipApplicationLocked(application);
    const lockMessage = getMembershipApplicationLockMessage(application);

    const handleSave = async () => {
        setFieldError("");

        if (applicationLocked) {
            setFieldError(lockMessage);
            setEditing(false);
            return;
        }

        if (professionalBackground.length > 2000) {
            setFieldError("Professional background must be 2000 characters or fewer.");
            return;
        }

        await onUpdateApplication(application.id, {
            professional_background: professionalBackground.trim(),
        });

        setEditing(false);
    };

    return (
        <section className="mem-app-card" aria-labelledby="mem-app-detail-title">
            <div className="mem-app-detail-header">
                <div>
                    <h2 id="mem-app-detail-title">Application Detail</h2>
                    <p>Review application metadata and supporting documents.</p>
                </div>
                <MembershipApplicationStatusBadge status={application.status} />
            </div>

            {detailError ? (
                <p className="mem-app-inline-error">{detailError}</p>
            ) : null}

            <dl className="mem-app-detail-grid">
                <div>
                    <dt>Application ID</dt>
                    <dd>{application.id}</dd>
                </div>
                <div>
                    <dt>Applicant</dt>
                    <dd>{getApplicantName(application)}</dd>
                </div>
                <div>
                    <dt>Applicant Email</dt>
                    <dd>{getApplicantEmail(application) || "Not available"}</dd>
                </div>
                <div>
                    <dt>Membership Type</dt>
                    <dd>{getMembershipTypeLabel(application)}</dd>
                </div>
                <div>
                    <dt>Submitted At</dt>
                    <dd>{formatDateTime(application.submitted_at)}</dd>
                </div>
                <div>
                    <dt>Created At</dt>
                    <dd>{formatDateTime(application.created_at)}</dd>
                </div>
                <div>
                    <dt>Updated At</dt>
                    <dd>{formatDateTime(application.updated_at)}</dd>
                </div>
            </dl>

            <ApprovalProgressSection application={application} />

            <div className="mem-app-background-section">
                <div className="mem-app-detail-subheader">
                    <h3>Professional Background</h3>
                    {!applicationLocked ? (
                        <div className="mem-app-action-row">
                            <button
                                className="mem-app-secondary-button"
                                type="button"
                                disabled={saving}
                                onClick={() => setEditing((current) => !current)}
                            >
                                {editing ? "Cancel" : "Edit"}
                            </button>
                            <button
                                className="mem-app-secondary-button mem-app-danger-button"
                                type="button"
                                disabled={saving}
                                onClick={() => onDeleteApplication(application)}
                            >
                                Delete
                            </button>
                        </div>
                    ) : null}
                </div>

                {applicationLocked ? (
                    <p className="mem-app-inline-warning">{lockMessage}</p>
                ) : null}

                {editing && !applicationLocked ? (
                    <div className="mem-app-edit-box">
                        <label className="mem-app-field">
                            <span>Professional Background</span>
                            <textarea
                                rows={5}
                                maxLength={2000}
                                value={professionalBackground}
                                disabled={saving}
                                onChange={(event) => {
                                    setProfessionalBackground(event.target.value);
                                    setFieldError("");
                                }}
                            />
                            <small>{professionalBackground.length}/2000 characters</small>
                        </label>
                        {fieldError ? (
                            <p className="mem-app-inline-error" role="alert">
                                {fieldError}
                            </p>
                        ) : null}
                        <button
                            className="mem-app-primary-button"
                            type="button"
                            disabled={saving}
                            onClick={handleSave}
                        >
                            {saving ? "Saving..." : "Save Changes"}
                        </button>
                    </div>
                ) : (
                    <p className="mem-app-background-text">
                        {application.professional_background ||
                            "No professional background was provided."}
                    </p>
                )}
            </div>

            <MembershipApplicationDocuments
                applicationId={application.id}
                deletingDocumentId={deletingDocumentId}
                documents={documents}
                documentsError={documentsError}
                documentsLoading={documentsLoading}
                onDeleteDocument={onDeleteDocument}
                onUploadDocument={onUploadDocument}
                readOnly={applicationLocked}
                readOnlyMessage={lockMessage}
                uploadingDocument={uploadingDocument}
            />
        </section>
    );
};

export default MembershipApplicationDetail;
