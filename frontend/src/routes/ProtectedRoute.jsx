import { Navigate, useLocation } from "react-router-dom";

import { useAuth } from "@/hooks/useAuth";

const RouteLoader = () => (
    <div className="flex min-h-screen items-center justify-center bg-[#FFF2CC] text-sm font-medium text-gray-700">
        Checking session...
    </div>
);

const ProtectedRoute = ({ children }) => {
    const location = useLocation();
    const { accessToken, isAuthenticated, logoutReason, status } = useAuth();

    if (status === "loading") {
        return <RouteLoader />;
    }

    if (!isAuthenticated && !accessToken) {
        if (logoutReason === "session_expired" || logoutReason === "token_expired") {
            return (
                <Navigate
                    to="/session-expired"
                    state={{ from: location }}
                    replace
                />
            );
        }

        return <Navigate to="/login" state={{ from: location }} replace />;
    }

    return children;
};

export default ProtectedRoute;
