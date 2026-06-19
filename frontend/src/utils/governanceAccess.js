const MEMBERSHIP_MANAGEMENT_POSITIONS = new Set([
    "president",
    "deputy_president",
    "secretary",
    "finance",
    "accountant",
]);

export const getCommitteePosition = (user) =>
    user?.committee_position ??
    user?.committee_profile?.position ??
    user?.committee_profile?.committee_position ??
    null;

const normalizePosition = (position) =>
    String(position ?? "")
        .trim()
        .toLowerCase()
        .replace(/[\s-]+/g, "_");

export const canManageMembershipTypes = (user) => {
    if (
        user?.is_super_admin ||
        user?.is_superuser ||
        user?.role === "super_admin"
    ) {
        return true;
    }

    if (!user?.is_committee_member && user?.role !== "committee") {
        return false;
    }

    if (user?.is_committee_active === false) {
        return false;
    }

    return MEMBERSHIP_MANAGEMENT_POSITIONS.has(
        normalizePosition(getCommitteePosition(user))
    );
};

export const canVoteOnApprovals = (user) => {
    if (
        user?.is_super_admin ||
        user?.is_superuser ||
        user?.role === "super_admin"
    ) {
        return true;
    }

    if (!user?.is_committee_member && user?.role !== "committee") {
        return false;
    }

    return user?.is_committee_active !== false;
};

export default canManageMembershipTypes;
