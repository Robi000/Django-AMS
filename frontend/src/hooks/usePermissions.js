import { useCallback, useMemo } from "react";

import { useAuth } from "@/hooks/useAuth";
import {
    canAccessRoute,
    getUserPermissions,
    hasPermission,
    hasRole,
} from "@/utils/permissionUtils";

export const usePermissions = () => {
    const { user } = useAuth();

    const permissions = useMemo(() => getUserPermissions(user), [user]);

    return {
        permissions,
        can: useCallback(
            (permission) => hasPermission(user, permission),
            [user]
        ),
        canAccess: useCallback((route) => canAccessRoute(user, route), [user]),
        hasRole: useCallback((roles) => hasRole(user, roles), [user]),
    };
};

export default usePermissions;
