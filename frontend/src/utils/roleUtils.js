import {
    COMMITTEE_ROLES,
    FINANCE_ROLES,
    ROLE_LABELS,
    ROLES,
    USER_CLASSES,
} from "@/constants/roles";

export const normalizeRole = (role) =>
    String(role ?? "")
        .trim()
        .replace(/[\s-]+/g, "_")
        .toUpperCase();

export const getCommitteePosition = (user) =>
    normalizeRole(
        user?.committee_position ??
            user?.committeePosition ??
            user?.committee_profile?.position ??
            user?.committeeProfile?.position
    );

export const hasMemberRecord = (user) =>
    Boolean(
        user?.is_member ??
            user?.isMember ??
            user?.member_id ??
            user?.memberId ??
            user?.member?.id
    );

export const hasActiveCommitteeProfile = (user) => {
    if (!user) {
        return false;
    }

    const committeeProfile = user.committee_profile ?? user.committeeProfile;
    const committeeFlag = Boolean(
        user.is_committee_member ?? user.isCommitteeMember
    );
    const activeFlag =
        user.is_committee_active ??
        user.isCommitteeActive ??
        committeeProfile?.is_active ??
        committeeProfile?.isActive ??
        committeeFlag;

    return Boolean(committeeFlag && activeFlag !== false);
};

export const getUserRole = (user) => {
    if (!user) {
        return ROLES.GUEST;
    }

    if (user.is_superuser || user.is_admin || user.is_staff) {
        return ROLES.SUPER_ADMIN;
    }

    const committeePosition = getCommitteePosition(user);

    if (
        hasActiveCommitteeProfile(user) &&
        committeePosition &&
        COMMITTEE_ROLES.includes(committeePosition)
    ) {
        return committeePosition;
    }

    const explicitRole = normalizeRole(user.role);

    if (explicitRole === ROLES.MEMBER && hasMemberRecord(user)) {
        return explicitRole;
    }

    if (explicitRole === ROLES.USER) {
        return explicitRole;
    }

    return hasMemberRecord(user) ? ROLES.MEMBER : ROLES.USER;
};

export const getUserClass = (user) => {
    if (!user) {
        return USER_CLASSES.PUBLIC;
    }

    if (user.is_superuser || user.is_admin || user.is_staff) {
        return USER_CLASSES.SUPER_ADMIN;
    }

    if (isFinanceGovernanceUser(user)) {
        return USER_CLASSES.FINANCE_GOVERNANCE;
    }

    if (hasActiveCommitteeProfile(user)) {
        return USER_CLASSES.COMMITTEE;
    }

    if (hasMemberRecord(user)) {
        return USER_CLASSES.MEMBER;
    }

    return USER_CLASSES.USER;
};

export const getRoleLabel = (role) => ROLE_LABELS[normalizeRole(role)] ?? "Guest";

export const hasCommitteeAccess = (userOrPosition) => {
    if (typeof userOrPosition !== "string") {
        return (
            Boolean(userOrPosition?.is_superuser) ||
            hasActiveCommitteeProfile(userOrPosition)
        );
    }

    const role = normalizeRole(userOrPosition);

    return role === ROLES.SUPER_ADMIN || COMMITTEE_ROLES.includes(role);
};

export const isFinanceGovernanceUser = (userOrPosition) => {
    if (typeof userOrPosition !== "string") {
        if (!userOrPosition) {
            return false;
        }

        if (userOrPosition.is_superuser === true) {
            return true;
        }

        const committeePosition = getCommitteePosition(userOrPosition);

        return (
            hasActiveCommitteeProfile(userOrPosition) &&
            FINANCE_ROLES.includes(committeePosition)
        );
    }

    const role = normalizeRole(userOrPosition);

    return FINANCE_ROLES.includes(role);
};

export const hasFinanceAccess = isFinanceGovernanceUser;

export { COMMITTEE_ROLES as COMMITTEE_POSITIONS };
