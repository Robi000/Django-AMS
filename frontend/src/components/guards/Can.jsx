import { usePermissions } from "@/hooks/usePermissions";

const Can = ({ children, fallback = null, permissions = [] }) => {
    const { can } = usePermissions();

    if (can(permissions)) {
        return children;
    }

    return fallback;
};

export default Can;
