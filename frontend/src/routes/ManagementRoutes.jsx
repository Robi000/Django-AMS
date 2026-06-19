import { lazy } from "react";
import { Navigate, Outlet, Route, Routes } from "react-router-dom";

import DashboardLayout from "@/layouts/DashboardLayout";
import useAuthStore from "@/store/authStore";
import { canManageMembershipTypes } from "@/utils/governanceAccess";

const MembershipManagementPage = lazy(() =>
    import("@/pages/membership-management/MembershipManagementPage")
);

const ManagementAccessGuard = () => {
    const user = useAuthStore((state) => state.user);

    if (!canManageMembershipTypes(user)) {
        return <Navigate to="/dashboard" replace />;
    }

    return <Outlet />;
};

const ManagementRoutes = () => {
    return (
        <Routes>
            <Route element={<DashboardLayout />}>
                <Route element={<ManagementAccessGuard />}>
                    <Route
                        index
                        element={<Navigate to="/management/membership" replace />}
                    />
                    <Route
                        path="membership"
                        element={<MembershipManagementPage />}
                    />
                    <Route
                        path="membership-types"
                        element={
                            <Navigate
                                to="/management/membership?tab=types"
                                replace
                            />
                        }
                    />
                    <Route
                        path="*"
                        element={<Navigate to="/management/membership" replace />}
                    />
                </Route>
            </Route>
        </Routes>
    );
};

export default ManagementRoutes;
