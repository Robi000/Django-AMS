import { useEffect, useMemo, useRef, useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { Link } from "react-router-dom";
import { z } from "zod";

import env from "@/config/env";
import { normalizeAuthenticatedUser } from "@/services/authService";
import {
    useGetProfilePortalQuery,
    useReplaceMemberDocumentMutation,
    useUpdateProfileMutation,
    useUploadMemberDocumentMutation,
} from "@/services/profilePortalApi";
import useAuthStore from "@/store/authStore";
import notify from "@/utils/toast";
import "@/pages/profile/ProfilePortalPage.css";

const PROFILE_COMPLETION_FIELDS = [
    "profile_picture",
    "first_name",
    "last_name",
    "phone_number",
    "address",
    "professional_title",
    "bio",
];

const PENDING_STATUSES = new Set([
    "applied",
    "pending",
    "under_review",
    "approval_pending",
]);

const profileSchema = z.object({
    first_name: z.string().trim().min(1, "First Name Required"),
    last_name: z.string().trim().min(1, "Last Name Required"),
    phone_number: z.string().trim().max(32, "Phone number is too long.").optional(),
    address: z.string().trim().max(500, "Address must be 500 characters or fewer.").optional(),
    professional_title: z
        .string()
        .trim()
        .max(150, "Professional title must be 150 characters or fewer.")
        .optional(),
    bio: z.string().trim().max(1000, "Bio must be 1000 characters or fewer.").optional(),
    profile_picture: z.any().optional(),
});

const defaultProfileValues = {
    address: "",
    bio: "",
    first_name: "",
    last_name: "",
    phone_number: "",
    professional_title: "",
    profile_picture: undefined,
};

const isPresent = (value) => {
    if (value === null || value === undefined) {
        return false;
    }

    return String(value).trim() !== "";
};

const formatStatus = (value, fallback = "Not available") => {
    if (!isPresent(value)) {
        return fallback;
    }

    return String(value)
        .replace(/_/g, " ")
        .replace(/\s+/g, " ")
        .trim()
        .replace(/\b\w/g, (letter) => letter.toUpperCase());
};

const formatDate = (value) => {
    if (!value) {
        return "Not available";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return value;
    }

    return new Intl.DateTimeFormat("en-GB", {
        day: "2-digit",
        month: "short",
        year: "numeric",
    }).format(date);
};

const formatMoney = (value) => {
    if (value === null || value === undefined || value === "") {
        return "Not available";
    }

    const number = Number(value);

    if (Number.isNaN(number)) {
        return `${value} ETB`;
    }

    return `${number.toLocaleString("en-US", {
        maximumFractionDigits: 2,
        minimumFractionDigits: number % 1 === 0 ? 0 : 2,
    })} ETB`;
};

const formatBoolean = (value) => (value ? "Yes" : "No");

const resolveAssetUrl = (value) => {
    if (!value) {
        return "";
    }

    if (/^(https?:|data:|blob:)/i.test(value)) {
        return value;
    }

    if (value.startsWith("/")) {
        return `${env.API_BASE_URL}${value}`;
    }

    return `${env.API_BASE_URL}/${value}`;
};

const getAccountValue = (profile, key) =>
    profile?.[key] ?? profile?.user?.[key] ?? false;

const getFullName = (profile) => {
    const fullName = [profile?.first_name, profile?.last_name]
        .filter(Boolean)
        .join(" ")
        .trim();

    return fullName || profile?.email || profile?.user?.email || "Member";
};

const getInitials = (name) =>
    name
        .split(" ")
        .filter(Boolean)
        .slice(0, 2)
        .map((part) => part[0])
        .join("")
        .toUpperCase();

const getMembershipTypeName = (member, profile) =>
    member?.membership_type_detail?.name ??
    profile?.membership_type_label ??
    profile?.membership_type ??
    "Not available";

const getMembershipStatus = (member, profile) =>
    member?.status ?? profile?.membership_status ?? profile?.member?.status;

const getChangedByName = (user) => {
    const fullName = [user?.first_name, user?.last_name]
        .filter(Boolean)
        .join(" ")
        .trim();

    return fullName || user?.email || "System";
};

const calculateProfileCompletion = (profile) => {
    const completed = PROFILE_COMPLETION_FIELDS.filter((field) =>
        isPresent(profile?.[field])
    ).length;
    const total = PROFILE_COMPLETION_FIELDS.length;

    return {
        completed,
        percent: Math.round((completed / total) * 100),
        total,
    };
};

const calculateCountdown = (expiryDate) => {
    if (!expiryDate) {
        return {
            label: "Membership Expiry",
            value: "Not available",
            tone: "neutral",
        };
    }

    const expiry = new Date(expiryDate);

    if (Number.isNaN(expiry.getTime())) {
        return {
            label: "Membership Expiry",
            value: "Not available",
            tone: "neutral",
        };
    }

    const today = new Date();
    today.setHours(0, 0, 0, 0);
    expiry.setHours(0, 0, 0, 0);

    const difference = Math.ceil(
        (expiry.getTime() - today.getTime()) / (1000 * 60 * 60 * 24)
    );

    if (difference > 0) {
        return {
            label: "Membership Expires In",
            value: `${difference} Days`,
            tone: difference <= 30 ? "warning" : "positive",
        };
    }

    if (difference === 0) {
        return {
            label: "Membership Expires",
            value: "Today",
            tone: "warning",
        };
    }

    return {
        label: "Membership Expired",
        value: `${Math.abs(difference)} Days Ago`,
        tone: "danger",
    };
};

const getPortalErrorMessage = (error) => {
    const status = error?.status;
    const message = error?.data?.message;

    if (status === 401) {
        return "Your secure session is no longer authorized. Please sign in again to access the member portal.";
    }

    if (status === 403) {
        return "Your account does not have permission to open this membership portal.";
    }

    if (status === 404) {
        return "The requested membership profile could not be found.";
    }

    if (status === 500) {
        return "The membership portal service is temporarily unavailable. Please try again later.";
    }

    return message || "The membership portal could not be loaded. Please try again.";
};

const isPendingMembership = (status) =>
    PENDING_STATUSES.has(String(status ?? "").toLowerCase());

const StatusPill = ({ children, tone = "neutral" }) => (
    <span className={`profile-status-pill ${tone}`}>{children}</span>
);

const DetailRow = ({ label, value }) => (
    <div className="profile-detail-row">
        <dt>{label}</dt>
        <dd>{value || "Not available"}</dd>
    </div>
);

const ProfilePortalSkeleton = () => (
    <section className="profile-portal" aria-label="Loading member portal">
        <div className="profile-hero profile-skeleton-block hero" />
        <div className="profile-summary-grid">
            {[0, 1, 2, 3].map((item) => (
                <div className="profile-skeleton-block card" key={item} />
            ))}
        </div>
        <div className="profile-skeleton-block panel" />
        <div className="profile-skeleton-block table" />
    </section>
);

const PortalError = ({ error, onRetry }) => (
    <section className="profile-portal">
        <div className="profile-error-panel">
            <p className="profile-kicker">Secure member portal</p>
            <h1>Unable to Load Profile</h1>
            <p>{getPortalErrorMessage(error)}</p>
            <button className="profile-primary-button" type="button" onClick={onRetry}>
                Retry
            </button>
        </div>
    </section>
);

const MemberHeroHeader = ({ member, profile }) => {
    const fullName = getFullName(profile);
    const avatarUrl = resolveAssetUrl(profile?.profile_picture);
    const membershipTypeName = getMembershipTypeName(member, profile);
    const memberNumber =
        member?.member_number ?? profile?.member_number ?? "Not assigned";
    const email = profile?.email ?? profile?.user?.email ?? "Not available";
    const role = profile?.user?.role ?? profile?.role;
    const committeeLabel =
        profile?.committee_position_label ??
        profile?.committee_profile?.position_label ??
        profile?.committee_position;
    const badges = [
        profile?.email_verified ? "Email Verified" : null,
        profile?.is_active_member ? "Active Member" : null,
        profile?.is_committee_member ? "Committee Member" : null,
        committeeLabel ? formatStatus(committeeLabel) : null,
        getAccountValue(profile, "is_super_admin") ||
        getAccountValue(profile, "is_superuser")
            ? "Super Admin"
            : null,
        role && role !== "guest" ? formatStatus(role) : null,
    ].filter(Boolean);

    return (
        <header className="profile-hero">
            <div className="profile-avatar" aria-hidden="true">
                {avatarUrl ? (
                    <img src={avatarUrl} alt="" />
                ) : (
                    <span>{getInitials(fullName) || "M"}</span>
                )}
            </div>

            <div className="profile-hero-main">
                <p className="profile-kicker">National member record</p>
                <h1 id="profile-portal-title">{fullName}</h1>
                <p className="profile-title">
                    {profile?.professional_title || "Professional title not provided"}
                </p>
                <div className="profile-identity-list" aria-label="Member identity">
                    <span>{membershipTypeName}</span>
                    <span>{memberNumber}</span>
                    <span>{email}</span>
                </div>
                {badges.length ? (
                    <div className="profile-badge-list" aria-label="Account badges">
                        {badges.map((badge) => (
                            <StatusPill key={badge} tone="positive">
                                {badge}
                            </StatusPill>
                        ))}
                    </div>
                ) : null}
            </div>
        </header>
    );
};

const SummaryCards = ({ member, profile }) => {
    const cards = [
        {
            label: "Membership Status",
            value: formatStatus(getMembershipStatus(member, profile)),
            tone: String(getMembershipStatus(member, profile)).toLowerCase(),
        },
        {
            label: "Membership Type",
            value: getMembershipTypeName(member, profile),
            tone: "neutral",
        },
        {
            label: "Membership Expiry",
            value: formatDate(member?.expiry_date ?? profile?.member?.expiry_date),
            tone: "neutral",
        },
        {
            label: "Payment Status",
            value: formatStatus(member?.payment_status),
            tone: String(member?.payment_status ?? "").toLowerCase(),
        },
    ];

    return (
        <section className="profile-summary-grid" aria-label="Membership summary">
            {cards.map((card) => (
                <article className="profile-summary-card" key={card.label}>
                    <span>{card.label}</span>
                    <strong>{card.value}</strong>
                    <StatusPill tone={card.tone}>{card.value}</StatusPill>
                </article>
            ))}
        </section>
    );
};

const CompletionWidget = ({ completion }) => (
    <section className="profile-panel">
        <div className="profile-section-heading">
            <div>
                <p className="profile-kicker">Profile completion</p>
                <h2>Member Record Readiness</h2>
            </div>
            <strong className="profile-completion-percent">
                {completion.percent}%
            </strong>
        </div>
        <p className="profile-muted">
            {completion.completed} of {completion.total} Completed
        </p>
        <div
            className="profile-progress-track"
            role="progressbar"
            aria-valuemin="0"
            aria-valuemax="100"
            aria-valuenow={completion.percent}
        >
            <span style={{ width: `${completion.percent}%` }} />
        </div>
    </section>
);

const MembershipOverview = ({ member, profile }) => (
    <section className="profile-panel">
        <div className="profile-section-heading">
            <div>
                <p className="profile-kicker">Membership overview</p>
                <h2>Registration Information</h2>
            </div>
        </div>
        <dl className="profile-detail-list">
            <DetailRow
                label="Member Number"
                value={member?.member_number ?? profile?.member_number}
            />
            <DetailRow
                label="Membership Type"
                value={getMembershipTypeName(member, profile)}
            />
            <DetailRow label="Join Date" value={formatDate(member?.join_date)} />
            <DetailRow label="Expiry Date" value={formatDate(member?.expiry_date)} />
            <DetailRow
                label="Membership Status"
                value={formatStatus(getMembershipStatus(member, profile))}
            />
            <DetailRow
                label="Payment Status"
                value={formatStatus(member?.payment_status)}
            />
        </dl>
    </section>
);

const PackageDetails = ({ membershipType }) => (
    <section className="profile-panel">
        <div className="profile-section-heading">
            <div>
                <p className="profile-kicker">Membership package</p>
                <h2>{membershipType?.name ?? "Package Not Assigned"}</h2>
            </div>
        </div>
        <p className="profile-muted">
            {membershipType?.description || "No package description is available."}
        </p>
        <dl className="profile-detail-list compact">
            <DetailRow label="Annual Fee" value={formatMoney(membershipType?.fee_amount)} />
            <DetailRow
                label="Validity"
                value={
                    membershipType?.validity_period_months
                        ? `${membershipType.validity_period_months} Months`
                        : "Not available"
                }
            />
            <DetailRow
                label="Payment Required"
                value={
                    membershipType?.requires_payment === undefined
                        ? "Not available"
                        : formatBoolean(membershipType.requires_payment)
                }
            />
        </dl>
    </section>
);

const CountdownCard = ({ countdown }) => (
    <section className={`profile-countdown-card ${countdown.tone}`}>
        <p>{countdown.label}</p>
        <strong>{countdown.value}</strong>
    </section>
);

const MembershipEmptyState = ({ status }) => {
    if (isPendingMembership(status)) {
        return (
            <section className="profile-empty-state">
                <p className="profile-kicker">Membership application</p>
                <h2>Membership Application Under Review</h2>
                <p>Current application status: {formatStatus(status)}</p>
            </section>
        );
    }

    return (
        <section className="profile-empty-state">
            <p className="profile-kicker">Membership application</p>
            <h2>You are not yet an active member.</h2>
            <p>Apply for Membership</p>
            <Link className="profile-primary-link-button" to="/dashboard/membership/apply">
                Go To Membership Application
            </Link>
        </section>
    );
};

const ProfessionalProfileForm = ({ member, profile }) => {
    const [updateProfile, updateProfileState] = useUpdateProfileMutation();
    const setUser = useAuthStore((state) => state.setUser);
    const {
        formState: { errors, isDirty },
        handleSubmit,
        register,
        reset,
    } = useForm({
        defaultValues: defaultProfileValues,
        resolver: zodResolver(profileSchema),
    });

    useEffect(() => {
        reset({
            address: profile?.address ?? "",
            bio: profile?.bio ?? "",
            first_name: profile?.first_name ?? "",
            last_name: profile?.last_name ?? "",
            phone_number: profile?.phone_number ?? "",
            professional_title: profile?.professional_title ?? "",
            profile_picture: undefined,
        });
    }, [profile, reset]);

    const onSubmit = async (values) => {
        const profilePicture = values.profile_picture?.[0];

        try {
            const updatedProfile = await updateProfile({
                ...values,
                profile_picture: profilePicture,
            }).unwrap();
            setUser(normalizeAuthenticatedUser(updatedProfile));
            reset({
                address: updatedProfile?.address ?? "",
                bio: updatedProfile?.bio ?? "",
                first_name: updatedProfile?.first_name ?? "",
                last_name: updatedProfile?.last_name ?? "",
                phone_number: updatedProfile?.phone_number ?? "",
                professional_title: updatedProfile?.professional_title ?? "",
                profile_picture: undefined,
            });
            notify.success("Profile changes saved.");
        } catch (error) {
            notify.error(getPortalErrorMessage(error));
        }
    };

    return (
        <section className="profile-panel">
            <div className="profile-section-heading">
                <div>
                    <p className="profile-kicker">Professional profile</p>
                    <h2>Editable Member Information</h2>
                </div>
                <StatusPill>Read-only fields locked</StatusPill>
            </div>

            <form className="profile-form" onSubmit={handleSubmit(onSubmit)}>
                <div className="profile-form-grid">
                    <label className="profile-field">
                        <span>First Name</span>
                        <input
                            type="text"
                            aria-invalid={Boolean(errors.first_name)}
                            {...register("first_name")}
                        />
                        {errors.first_name ? (
                            <small>{errors.first_name.message}</small>
                        ) : null}
                    </label>
                    <label className="profile-field">
                        <span>Last Name</span>
                        <input
                            type="text"
                            aria-invalid={Boolean(errors.last_name)}
                            {...register("last_name")}
                        />
                        {errors.last_name ? (
                            <small>{errors.last_name.message}</small>
                        ) : null}
                    </label>
                    <label className="profile-field">
                        <span>Phone Number</span>
                        <input
                            type="tel"
                            aria-invalid={Boolean(errors.phone_number)}
                            {...register("phone_number")}
                        />
                        {errors.phone_number ? (
                            <small>{errors.phone_number.message}</small>
                        ) : null}
                    </label>
                    <label className="profile-field">
                        <span>Professional Title</span>
                        <input
                            type="text"
                            aria-invalid={Boolean(errors.professional_title)}
                            {...register("professional_title")}
                        />
                        {errors.professional_title ? (
                            <small>{errors.professional_title.message}</small>
                        ) : null}
                    </label>
                    <label className="profile-field wide">
                        <span>Address</span>
                        <textarea
                            rows="3"
                            aria-invalid={Boolean(errors.address)}
                            {...register("address")}
                        />
                        {errors.address ? <small>{errors.address.message}</small> : null}
                    </label>
                    <label className="profile-field wide">
                        <span>Bio</span>
                        <textarea
                            rows="5"
                            aria-invalid={Boolean(errors.bio)}
                            {...register("bio")}
                        />
                        {errors.bio ? <small>{errors.bio.message}</small> : null}
                    </label>
                    <label className="profile-field wide">
                        <span>Profile Picture</span>
                        <input type="file" accept="image/*" {...register("profile_picture")} />
                    </label>
                </div>

                <div className="profile-readonly-grid" aria-label="Read-only profile fields">
                    <label className="profile-field readonly">
                        <span>Email</span>
                        <input value={profile?.email ?? profile?.user?.email ?? ""} readOnly />
                    </label>
                    <label className="profile-field readonly">
                        <span>Member Number</span>
                        <input
                            value={member?.member_number ?? profile?.member_number ?? ""}
                            readOnly
                        />
                    </label>
                    <label className="profile-field readonly">
                        <span>Membership Type</span>
                        <input value={getMembershipTypeName(member, profile)} readOnly />
                    </label>
                    <label className="profile-field readonly">
                        <span>Role</span>
                        <input value={formatStatus(profile?.user?.role ?? profile?.role)} readOnly />
                    </label>
                </div>

                <div className="profile-form-actions">
                    <button
                        className="profile-primary-button"
                        type="submit"
                        disabled={updateProfileState.isLoading || !isDirty}
                    >
                        {updateProfileState.isLoading ? "Saving..." : "Save Changes"}
                    </button>
                </div>
            </form>
        </section>
    );
};

const DocumentsSection = ({ documents, memberId }) => {
    const [documentType, setDocumentType] = useState("");
    const [documentFile, setDocumentFile] = useState(null);
    const [message, setMessage] = useState("");
    const replaceInputRefs = useRef({});
    const [uploadDocument, uploadDocumentState] = useUploadMemberDocumentMutation();
    const [replaceDocument, replaceDocumentState] =
        useReplaceMemberDocumentMutation();

    const submitUpload = async (event) => {
        event.preventDefault();
        setMessage("");

        if (!memberId) {
            setMessage("A member record is required before uploading documents.");
            return;
        }

        if (!documentType.trim() || !documentFile) {
            setMessage("Document type and file are required.");
            return;
        }

        try {
            await uploadDocument({
                documentType: documentType.trim(),
                file: documentFile,
                memberId,
            }).unwrap();
            setDocumentType("");
            setDocumentFile(null);
            event.currentTarget.reset();
            notify.success("Document uploaded.");
        } catch (error) {
            notify.error(getPortalErrorMessage(error));
        }
    };

    const handleReplace = async (document, event) => {
        const file = event.target.files?.[0];

        if (!file) {
            return;
        }

        try {
            await replaceDocument({
                documentId: document.id,
                documentType: document.document_type,
                file,
                memberId,
            }).unwrap();
            notify.success("Document replaced.");
        } catch (error) {
            notify.error(getPortalErrorMessage(error));
        } finally {
            event.target.value = "";
        }
    };

    return (
        <section className="profile-panel">
            <div className="profile-section-heading">
                <div>
                    <p className="profile-kicker">Membership documents</p>
                    <h2>Document Register</h2>
                </div>
                <StatusPill>{documents.length} Documents</StatusPill>
            </div>

            {documents.length ? (
                <div className="profile-table-wrap">
                    <table className="profile-table">
                        <thead>
                            <tr>
                                <th scope="col">Document Type</th>
                                <th scope="col">Verification Status</th>
                                <th scope="col">Uploaded Date</th>
                                <th scope="col">Actions</th>
                            </tr>
                        </thead>
                        <tbody>
                            {documents.map((document) => {
                                const fileUrl = resolveAssetUrl(document.file);

                                return (
                                    <tr key={document.id}>
                                        <td>{formatStatus(document.document_type)}</td>
                                        <td>
                                            <StatusPill tone={document.verified_status}>
                                                {formatStatus(document.verified_status)}
                                            </StatusPill>
                                        </td>
                                        <td>{formatDate(document.created_at)}</td>
                                        <td>
                                            <div className="profile-table-actions">
                                                {fileUrl ? (
                                                    <>
                                                        <a href={fileUrl} target="_blank" rel="noreferrer">
                                                            View
                                                        </a>
                                                        <a href={fileUrl} download>
                                                            Download
                                                        </a>
                                                    </>
                                                ) : (
                                                    <span className="profile-muted">File unavailable</span>
                                                )}
                                                <button
                                                    className="profile-text-button"
                                                    type="button"
                                                    disabled={replaceDocumentState.isLoading}
                                                    onClick={() =>
                                                        replaceInputRefs.current[document.id]?.click()
                                                    }
                                                >
                                                    Replace
                                                </button>
                                                <input
                                                    className="profile-hidden-input"
                                                    type="file"
                                                    ref={(node) => {
                                                        replaceInputRefs.current[document.id] = node;
                                                    }}
                                                    onChange={(event) => handleReplace(document, event)}
                                                />
                                            </div>
                                        </td>
                                    </tr>
                                );
                            })}
                        </tbody>
                    </table>
                </div>
            ) : (
                <p className="profile-empty-text">No documents uploaded yet.</p>
            )}

            <form className="profile-document-upload" onSubmit={submitUpload}>
                <label className="profile-field">
                    <span>Document Type</span>
                    <input
                        type="text"
                        value={documentType}
                        onChange={(event) => setDocumentType(event.target.value)}
                        placeholder="Professional license, ID, certificate"
                    />
                </label>
                <label className="profile-field">
                    <span>File</span>
                    <input
                        type="file"
                        onChange={(event) =>
                            setDocumentFile(event.target.files?.[0] ?? null)
                        }
                    />
                </label>
                <button
                    className="profile-primary-button"
                    type="submit"
                    disabled={uploadDocumentState.isLoading}
                >
                    {uploadDocumentState.isLoading ? "Uploading..." : "Upload New"}
                </button>
            </form>
            {message ? <p className="profile-inline-error">{message}</p> : null}
        </section>
    );
};

const RenewalsSection = ({ renewals }) => (
    <section className="profile-panel">
        <div className="profile-section-heading">
            <div>
                <p className="profile-kicker">Renewal history</p>
                <h2>Membership Renewal Records</h2>
            </div>
            <StatusPill>{renewals.length} Records</StatusPill>
        </div>

        {renewals.length ? (
            <div className="profile-table-wrap">
                <table className="profile-table">
                    <thead>
                        <tr>
                            <th scope="col">Period</th>
                            <th scope="col">Start Date</th>
                            <th scope="col">End Date</th>
                            <th scope="col">Amount Due</th>
                            <th scope="col">Payment Status</th>
                            <th scope="col">Renewal Status</th>
                        </tr>
                    </thead>
                    <tbody>
                        {renewals.map((renewal) => (
                            <tr key={renewal.id}>
                                <td>{renewal.renewal_period || "Not available"}</td>
                                <td>{formatDate(renewal.period_start)}</td>
                                <td>{formatDate(renewal.period_end)}</td>
                                <td>{formatMoney(renewal.amount_due)}</td>
                                <td>
                                    <StatusPill tone={renewal.payment_status}>
                                        {formatStatus(renewal.payment_status)}
                                    </StatusPill>
                                </td>
                                <td>
                                    <StatusPill tone={renewal.renewal_status}>
                                        {formatStatus(renewal.renewal_status)}
                                    </StatusPill>
                                </td>
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>
        ) : (
            <p className="profile-empty-text">No renewal history available.</p>
        )}
    </section>
);

const TimelineSection = ({ history }) => {
    const timeline = [...history].sort(
        (first, second) =>
            new Date(first.timestamp).getTime() - new Date(second.timestamp).getTime()
    );

    return (
        <section className="profile-panel">
            <div className="profile-section-heading">
                <div>
                    <p className="profile-kicker">Membership timeline</p>
                    <h2>Status History</h2>
                </div>
            </div>

            {timeline.length ? (
                <ol className="profile-timeline">
                    {timeline.map((item) => (
                        <li key={item.id}>
                            <div className="profile-timeline-marker" aria-hidden="true" />
                            <div>
                                <strong>{formatStatus(item.new_status)}</strong>
                                <span>{formatDate(item.timestamp)}</span>
                                {item.reason ? <p>{item.reason}</p> : null}
                                <small>Changed by {getChangedByName(item.changed_by)}</small>
                            </div>
                        </li>
                    ))}
                </ol>
            ) : (
                <p className="profile-empty-text">No membership timeline available.</p>
            )}
        </section>
    );
};

const CommitteeInformation = ({ profile }) => {
    if (!profile?.is_committee_member) {
        return null;
    }

    const committeeProfile = profile.committee_profile ?? {};

    return (
        <section className="profile-panel">
            <div className="profile-section-heading">
                <div>
                    <p className="profile-kicker">Committee information</p>
                    <h2>Governance Appointment</h2>
                </div>
            </div>
            <dl className="profile-detail-list">
                <DetailRow
                    label="Committee Position"
                    value={formatStatus(
                        profile.committee_position_label ??
                            committeeProfile.position_label ??
                            profile.committee_position ??
                            committeeProfile.position
                    )}
                />
                <DetailRow
                    label="Appointment Date"
                    value={formatDate(
                        profile.appointed_at ?? committeeProfile.appointed_at
                    )}
                />
                <DetailRow
                    label="Status"
                    value={
                        profile.is_committee_active ?? committeeProfile.is_active
                            ? "Active"
                            : "Inactive"
                    }
                />
            </dl>
        </section>
    );
};

const AccountStatus = ({ profile }) => {
    const isSuperAdmin =
        getAccountValue(profile, "is_super_admin") ||
        getAccountValue(profile, "is_superuser");

    return (
        <section className="profile-panel">
            <div className="profile-section-heading">
                <div>
                    <p className="profile-kicker">Account status</p>
                    <h2>Identity and Access</h2>
                </div>
            </div>
            <dl className="profile-detail-list">
                <DetailRow
                    label="Role"
                    value={formatStatus(profile?.user?.role ?? profile?.role)}
                />
                <DetailRow
                    label="Email Verification"
                    value={profile?.email_verified ? "Verified" : "Not Verified"}
                />
                <DetailRow
                    label="MFA Status"
                    value={profile?.is_mfa_enabled ? "Enabled" : "Disabled"}
                />
                <DetailRow
                    label="Committee Status"
                    value={profile?.is_committee_member ? "Committee Member" : "Not Committee"}
                />
                <DetailRow
                    label="Account Type"
                    value={isSuperAdmin ? "Super Admin" : "Standard Account"}
                />
            </dl>
        </section>
    );
};

const ProfilePortalPage = () => {
    const authUser = useAuthStore((state) => state.user);
    const setUser = useAuthStore((state) => state.setUser);
    const portalCacheKey =
        authUser?.id ?? authUser?.email ?? authUser?.user?.id ?? "current-user";
    const { data, error, isFetching, isLoading, refetch } =
        useGetProfilePortalQuery(portalCacheKey, {
            refetchOnMountOrArgChange: true,
        });
    const profile = data?.profile;
    const member = data?.currentMember;
    const completion = useMemo(
        () => calculateProfileCompletion(profile),
        [profile]
    );
    const membershipStatus = getMembershipStatus(member, profile);
    const countdown = useMemo(
        () => calculateCountdown(member?.expiry_date ?? profile?.member?.expiry_date),
        [member?.expiry_date, profile?.member?.expiry_date]
    );
    const hasMemberRecord = Boolean(member);
    const documents = member?.documents ?? [];
    const renewals = member?.renewals ?? [];
    const statusHistory = member?.status_history ?? [];

    useEffect(() => {
        if (profile) {
            setUser(normalizeAuthenticatedUser(profile));
        }
    }, [profile, setUser]);

    if (isLoading) {
        return <ProfilePortalSkeleton />;
    }

    if (error || !profile) {
        return <PortalError error={error} onRetry={refetch} />;
    }

    return (
        <section className="profile-portal" aria-labelledby="profile-portal-title">
            {isFetching ? (
                <div className="profile-refresh-note">Refreshing portal data...</div>
            ) : null}

            <MemberHeroHeader member={member} profile={profile} />

            {!hasMemberRecord ? (
                <MembershipEmptyState status={membershipStatus} />
            ) : (
                <>
                    {isPendingMembership(membershipStatus) ? (
                        <MembershipEmptyState status={membershipStatus} />
                    ) : null}
                    <SummaryCards member={member} profile={profile} />
                    <CompletionWidget completion={completion} />
                    <div className="profile-info-grid">
                        <MembershipOverview member={member} profile={profile} />
                        <PackageDetails membershipType={member.membership_type_detail} />
                        <CountdownCard countdown={countdown} />
                    </div>
                </>
            )}

            <ProfessionalProfileForm member={member} profile={profile} />

            {hasMemberRecord ? (
                <>
                    <DocumentsSection documents={documents} memberId={member.id} />
                    <RenewalsSection renewals={renewals} />
                    <TimelineSection history={statusHistory} />
                </>
            ) : null}

            <CommitteeInformation profile={profile} />
            <AccountStatus profile={profile} />
        </section>
    );
};

export default ProfilePortalPage;
