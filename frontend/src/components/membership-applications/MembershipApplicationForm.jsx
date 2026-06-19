import { useMemo, useState } from "react";

const getTypeLabel = (type) =>
    type?.name ??
    type?.label ??
    type?.membership_type_label ??
    type?.id;

const formatAmount = (value) => {
    if (value === null || value === undefined || value === "") {
        return "";
    }

    const numberValue = Number(value);

    if (Number.isNaN(numberValue)) {
        return String(value);
    }

    return numberValue.toFixed(2);
};

const formatFee = (type) => {
    if (type?.requires_payment === false) {
        return "Free";
    }

    const fee = formatAmount(type?.fee_amount);
    return fee ? `${fee} ETB` : "0.00 ETB";
};

const formatValidity = (type) => {
    if (!type?.validity_period_months) {
        return "Not specified";
    }

    return `${type.validity_period_months} months`;
};

const getActiveTypes = (membershipTypes) =>
    membershipTypes.filter((type) => type?.is_active !== false);

const MembershipApplicationForm = ({
    disabled,
    membershipTypes,
    onCreate,
    submitting,
    typesError,
    typesLoading,
}) => {
    const [membershipType, setMembershipType] = useState("");
    const [professionalBackground, setProfessionalBackground] = useState("");
    const [fieldError, setFieldError] = useState("");
    const activeTypes = useMemo(
        () => getActiveTypes(membershipTypes),
        [membershipTypes]
    );
    const noActiveTypes = !typesLoading && activeTypes.length === 0;

    const handleSubmit = async (event) => {
        event.preventDefault();
        setFieldError("");

        if (!membershipType) {
            setFieldError("Membership type is required.");
            return;
        }

        if (professionalBackground.length > 2000) {
            setFieldError("Professional background must be 2000 characters or fewer.");
            return;
        }

        await onCreate({
            membership_type: membershipType,
            professional_background: professionalBackground.trim(),
        });

        setMembershipType("");
        setProfessionalBackground("");
    };

    return (
        <section
            className="mem-app-card mem-app-form-card"
            aria-labelledby="mem-app-create-title"
        >
            <div className="mem-app-section-heading">
                <h2 id="mem-app-create-title">Create Membership Application</h2>
                <p>
                    Select a membership type and submit your application. Applicant
                    ownership is assigned by the server from your signed-in account.
                </p>
            </div>

            {typesLoading ? (
                <p className="mem-app-muted">Loading membership types...</p>
            ) : null}

            {typesError ? (
                <p className="mem-app-inline-error">{typesError}</p>
            ) : null}

            {noActiveTypes ? (
                <p className="mem-app-inline-warning">
                    No active membership types are available at the moment.
                </p>
            ) : null}

            <form className="mem-app-form" onSubmit={handleSubmit} noValidate>
                <fieldset
                    className="mem-app-type-fieldset"
                    disabled={disabled || submitting || typesLoading || noActiveTypes}
                >
                    <legend>Membership Type</legend>
                    <div className="mem-app-type-grid">
                        {activeTypes.map((type) => {
                            const selected = membershipType === String(type.id);

                            return (
                                <label
                                    className={
                                        selected
                                            ? "mem-app-type-card mem-app-type-card-selected"
                                            : "mem-app-type-card"
                                    }
                                    key={type.id}
                                >
                                    <input
                                        type="radio"
                                        name="membership_type"
                                        value={type.id}
                                        checked={selected}
                                        required
                                        onChange={(event) => {
                                            setMembershipType(event.target.value);
                                            setFieldError("");
                                        }}
                                    />
                                    <span className="mem-app-type-card-body">
                                        <strong>{getTypeLabel(type)}</strong>
                                        <span className="mem-app-type-description">
                                            {type.description ||
                                                "No description has been provided."}
                                        </span>
                                        <span className="mem-app-type-meta">
                                            <span>Fee: {formatFee(type)}</span>
                                            <span>
                                                Validity: {formatValidity(type)}
                                            </span>
                                            <span>
                                                Payment Required:{" "}
                                                {type.requires_payment === false
                                                    ? "No"
                                                    : "Yes"}
                                            </span>
                                        </span>
                                    </span>
                                </label>
                            );
                        })}
                    </div>
                </fieldset>

                <label className="mem-app-field">
                    <span>Professional Background</span>
                    <textarea
                        value={professionalBackground}
                        maxLength={2000}
                        disabled={disabled || submitting}
                        onChange={(event) => {
                            setProfessionalBackground(event.target.value);
                            setFieldError("");
                        }}
                        placeholder="Briefly describe your professional background, education, experience, or reason for joining."
                        rows={5}
                    />
                    <small>{professionalBackground.length}/2000 characters</small>
                </label>

                {fieldError ? (
                    <p className="mem-app-inline-error" role="alert">
                        {fieldError}
                    </p>
                ) : null}

                <div className="mem-app-form-actions">
                    <button
                        className="mem-app-primary-button"
                        type="submit"
                        disabled={
                            disabled ||
                            submitting ||
                            typesLoading ||
                            noActiveTypes ||
                            !membershipType
                        }
                    >
                        {submitting ? "Submitting..." : "Submit Application"}
                    </button>
                </div>
            </form>
        </section>
    );
};

export default MembershipApplicationForm;
