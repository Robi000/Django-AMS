const STATUS_TONES = {
    applied: "info",
    pending: "warning",
    under_review: "info",
    approved: "success",
    active: "success",
    rejected: "error",
    suspended: "error",
    expired: "warning",
};

const formatStatusLabel = (status) => {
    if (!status) {
        return "Unknown";
    }

    return String(status)
        .replace(/_/g, " ")
        .replace(/\b\w/g, (letter) => letter.toUpperCase());
};

const MembershipApplicationStatusBadge = ({ status }) => {
    const tone = STATUS_TONES[status] ?? "neutral";

    return (
        <span className={`mem-app-status mem-app-status-${tone}`}>
            {formatStatusLabel(status)}
        </span>
    );
};

export default MembershipApplicationStatusBadge;
