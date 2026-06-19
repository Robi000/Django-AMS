const STATUS_STYLE_MAP = {
    active: "success",
    approved: "success",
    applied: "info",
    pending: "warning",
    rejected: "error",
    under_review: "warning",
};

const formatStatus = (status) => {
    if (!status) {
        return "Not set";
    }

    return String(status).replace(/_/g, " ");
};

const AdmissionStatusBadge = ({ status }) => {
    const style = STATUS_STYLE_MAP[status] ?? "neutral";

    return (
        <span className={`mem-vote-status mem-vote-status-${style}`}>
            {formatStatus(status)}
        </span>
    );
};

export default AdmissionStatusBadge;
