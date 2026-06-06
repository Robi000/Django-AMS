import { usePermissions } from "@/hooks/usePermissions";

const ShowForRole = ({ children, fallback = null, roles = [] }) => {
    const { hasRole } = usePermissions();

    if (hasRole(roles)) {
        return children;
    }

    return fallback;
};

export default ShowForRole;
