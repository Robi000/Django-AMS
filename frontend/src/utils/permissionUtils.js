import { ROLE_PERMISSIONS } from "@/constants/permissions";
import { ROLES } from "@/constants/roles";
import {
    getUserRole,
    hasCommitteeAccess,
    isFinanceGovernanceUser,
    normalizeRole,
} from "@/utils/roleUtils";

export const isAuthenticatedUser = (user) =>
    Boolean(user && getUserRole(user) !== ROLES.GUEST);

export const isCommittee = (user) =>
    Boolean(user?.is_committee_member) || hasCommitteeAccess(user);

export const getUserPermissions = (user) => {
    const role = getUserRole(user);
    const rolePermissions = ROLE_PERMISSIONS[role] ?? [];
    const explicitPermissions = user?.permissions ?? [];

    return Array.from(new Set([...rolePermissions, ...explicitPermissions]));
};

export const hasRole = (user, roles = []) => {
    const normalizedRoles = Array.isArray(roles) ? roles : [roles];
    const allowedRoles = normalizedRoles.map(normalizeRole);
    const role = getUserRole(user);

    return role === ROLES.SUPER_ADMIN || allowedRoles.includes(role);
};

export const hasPermission = (user, permission) => {
    if (getUserRole(user) === ROLES.SUPER_ADMIN) {
        return true;
    }

    const requiredPermissions = Array.isArray(permission)
        ? permission
        : [permission];
    const userPermissions = getUserPermissions(user);

    return requiredPermissions.every((item) => userPermissions.includes(item));
};

export const canAccessRoute = (user, route = {}) => {
    if (route.protected && !isAuthenticatedUser(user)) {
        return false;
    }

    if (route.committeeOnly && !isCommittee(user)) {
        return false;
    }

    if (route.financeGovernanceOnly && !isFinanceGovernanceUser(user)) {
        return false;
    }

    if (route.allowedRoles?.length && !hasRole(user, route.allowedRoles)) {
        return false;
    }

    if (
        route.requiredPermissions?.length &&
        !hasPermission(user, route.requiredPermissions)
    ) {
        return false;
    }

    return true;
};

export const filterAuthorizedItems = (items = [], user) =>
    items
        .filter((item) => canAccessRoute(user, item))
        .map((item) => ({
            ...item,
            children: item.children
                ? filterAuthorizedItems(item.children, user)
                : undefined,
        }))
        .filter((item) => !item.children || item.children.length > 0);
