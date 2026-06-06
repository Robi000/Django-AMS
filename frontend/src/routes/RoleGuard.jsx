import ForbiddenPage from "@/pages/errors/ForbiddenPage";
import { usePermissions } from "@/hooks/usePermissions";

const RoleGuard = ({ allowedRoles = [], children, fallback = <ForbiddenPage /> }) => {
    const { hasRole } = usePermissions();

    if (!allowedRoles.length || hasRole(allowedRoles)) {
        return children;
    }

    return fallback;
};

export default RoleGuard;
