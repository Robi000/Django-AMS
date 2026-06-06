import { PERMISSIONS } from "@/constants/permissions";
import {
    AUTHENTICATED_ROLES,
    COMMITTEE_ROLES,
    FINANCE_ROLES,
    ROLES,
} from "@/constants/roles";

export const ROUTE_PERMISSIONS = {
    DASHBOARD: {
        protected: true,
        allowedRoles: AUTHENTICATED_ROLES,
        requiredPermissions: [PERMISSIONS.DASHBOARD_VIEW],
    },
    MEMBERSHIP: {
        protected: true,
        allowedRoles: [
            ROLES.USER,
            ROLES.MEMBER,
            ...COMMITTEE_ROLES,
            ROLES.SUPER_ADMIN,
        ],
        requiredPermissions: [PERMISSIONS.MEMBERSHIP_VIEW],
    },
    COMMITTEE: {
        protected: true,
        committeeOnly: true,
        allowedRoles: [ROLES.SUPER_ADMIN, ...COMMITTEE_ROLES],
    },
    FINANCE: {
        protected: true,
        financeGovernanceOnly: true,
        allowedRoles: FINANCE_ROLES,
        requiredPermissions: [PERMISSIONS.FINANCE_VIEW],
    },
    ADMIN: {
        protected: true,
        allowedRoles: [ROLES.SUPER_ADMIN],
    },
    PUBLIC: {
        protected: false,
        allowedRoles: Object.values(ROLES),
    },
};
