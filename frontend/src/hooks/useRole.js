import { useMemo } from "react";

import { COMMITTEE_ROLES, FINANCE_ROLES, ROLES } from "@/constants/roles";
import { useAuth } from "@/hooks/useAuth";
import {
    getCommitteePosition,
    getRoleLabel,
    getUserRole,
} from "@/utils/roleUtils";

export const useRole = () => {
    const { user } = useAuth();

    return useMemo(() => {
        const role = getUserRole(user);
        const committeePosition = getCommitteePosition(user);

        return {
            role,
            roleLabel: getRoleLabel(role),
            committeePosition,
            isSuperAdmin: role === ROLES.SUPER_ADMIN,
            isPresident: role === ROLES.PRESIDENT,
            isDeputyPresident: role === ROLES.DEPUTY_PRESIDENT,
            isSecretary: role === ROLES.SECRETARY,
            isFinance: role === ROLES.FINANCE,
            isAccountant: role === ROLES.ACCOUNTANT,
            isMember: role === ROLES.MEMBER,
            isGuest: role === ROLES.GUEST,
            isCommittee: role === ROLES.SUPER_ADMIN || COMMITTEE_ROLES.includes(role),
            hasFinanceVisibility: FINANCE_ROLES.includes(role),
        };
    }, [user]);
};

export default useRole;
