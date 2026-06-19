export const LOCKED_MEMBERSHIP_APPLICATION_STATUSES = new Set([
    "approved",
    "active",
    "rejected",
    "suspended",
    "expired",
]);

export const isMembershipApplicationLocked = (application) =>
    LOCKED_MEMBERSHIP_APPLICATION_STATUSES.has(application?.status);

const formatDateTime = (value) => {
    if (!value) {
        return "";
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

export const getMembershipApplicationLockMessage = (application) => {
    if (!isMembershipApplicationLocked(application)) {
        return "";
    }

    if (application?.status === "active") {
        return "This application has already been activated as a member. Editing, deleting, and document uploads are locked.";
    }

    if (application?.status === "approved") {
        return "This application has already been approved. Editing, deleting, and document uploads are locked.";
    }

    if (application?.status === "rejected") {
        if (application?.can_reapply) {
            return "This application was rejected. Editing, deleting, and document uploads are locked, but you may submit a new application.";
        }

        if (application?.reapply_available_at) {
            return `This application was rejected. Editing, deleting, and document uploads are locked. You may reapply after ${formatDateTime(application.reapply_available_at)}.`;
        }

        return "This application was rejected. Editing, deleting, and document uploads are locked. You may reapply 15 days after rejection.";
    }

    return "This application is resolved. Editing, deleting, and document uploads are locked.";
};
