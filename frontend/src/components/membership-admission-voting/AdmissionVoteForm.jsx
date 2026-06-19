import { useEffect, useState } from "react";

const DECISION_OPTIONS = [
    { label: "Approve", value: "approve" },
    { label: "Reject", value: "reject" },
    { label: "Abstain", value: "abstain" },
];

const AdmissionVoteForm = ({
    approvalRequestId,
    disabledReason,
    hideVotingControls,
    onSubmit,
    submitting,
    voteSubmitted,
}) => {
    const [decision, setDecision] = useState("");
    const [comments, setComments] = useState("");
    const [fieldError, setFieldError] = useState("");

    useEffect(() => {
        setDecision("");
        setComments("");
        setFieldError("");
    }, [approvalRequestId]);

    if (hideVotingControls) {
        return (
            <section className="mem-vote-vote-panel" aria-labelledby="mem-vote-form-title">
                <h3 id="mem-vote-form-title">Admission vote</h3>
                <p className="mem-vote-inline-error">
                    You do not have permission to vote on this request.
                </p>
            </section>
        );
    }

    if (disabledReason) {
        return (
            <section className="mem-vote-vote-panel" aria-labelledby="mem-vote-form-title">
                <h3 id="mem-vote-form-title">Admission vote</h3>
                <p className="mem-vote-inline-warning">{disabledReason}</p>
            </section>
        );
    }

    const handleSubmit = async (event) => {
        event.preventDefault();
        setFieldError("");

        if (!approvalRequestId) {
            setFieldError("No approval request is attached to this application yet.");
            return;
        }

        if (!decision) {
            setFieldError("Decision is required.");
            return;
        }

        if (comments.length > 1000) {
            setFieldError("Comments must be 1000 characters or fewer.");
            return;
        }

        await onSubmit({
            approval_request: approvalRequestId,
            decision,
            comments,
        });
    };

    return (
        <section className="mem-vote-vote-panel" aria-labelledby="mem-vote-form-title">
            <h3 id="mem-vote-form-title">Admission vote</h3>
            <form className="mem-vote-form" onSubmit={handleSubmit} noValidate>
                <fieldset className="mem-vote-fieldset" disabled={submitting || voteSubmitted}>
                    <legend>Decision</legend>
                    <div className="mem-vote-decision-group">
                        {DECISION_OPTIONS.map((option) => (
                            <label className="mem-vote-radio" key={option.value}>
                                <input
                                    type="radio"
                                    name="admission-decision"
                                    value={option.value}
                                    checked={decision === option.value}
                                    onChange={(event) =>
                                        setDecision(event.target.value)
                                    }
                                />
                                <span>{option.label}</span>
                            </label>
                        ))}
                    </div>
                </fieldset>

                <label className="mem-vote-field">
                    <span>Comments</span>
                    <textarea
                        value={comments}
                        maxLength={1000}
                        disabled={submitting || voteSubmitted}
                        onChange={(event) => setComments(event.target.value)}
                        placeholder="Write a short committee comment for this decision."
                        rows={4}
                    />
                    <small>{comments.length}/1000 characters</small>
                </label>

                {fieldError ? (
                    <p className="mem-vote-inline-error" role="alert">
                        {fieldError}
                    </p>
                ) : null}

                <button
                    className="mem-vote-button mem-vote-button-primary"
                    type="submit"
                    disabled={submitting || voteSubmitted}
                >
                    {voteSubmitted
                        ? "Vote Submitted"
                        : submitting
                          ? "Submitting..."
                          : "Submit Vote"}
                </button>
            </form>
        </section>
    );
};

export default AdmissionVoteForm;
