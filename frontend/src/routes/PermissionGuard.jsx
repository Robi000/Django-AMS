import { usePermissions } from "@/hooks/usePermissions";
import ForbiddenPage from "@/pages/errors/ForbiddenPage";

const PermissionGuard = ({
    children,
    fallback = <ForbiddenPage />,
    requiredPermissions = [],
}) => {
    const { can } = usePermissions();

    if (!requiredPermissions.length || can(requiredPermissions)) {
        return children;
    }

    return fallback;
};

export default PermissionGuard;
