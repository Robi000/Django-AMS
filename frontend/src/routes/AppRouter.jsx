import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";

import LoadingScreen from "@/components/common/LoadingScreen";
import { useAuthBootstrap } from "@/hooks/useAuthBootstrap";
import { useAuthSessionEvents } from "@/hooks/useAuthSessionEvents";
import AuthLayout from "@/layouts/AuthLayout";
import DashboardLayout from "@/layouts/DashboardLayout";
import GuestRoute from "@/routes/GuestRoute";
import ProtectedRoute from "@/routes/ProtectedRoute";
import { authRoutes } from "@/routes/routeConfig";
import useAuthStore from "@/store/authStore";

const DashboardRoutes = lazy(() => import("@/routes/DashboardRoutes"));
const ManagementRoutes = lazy(() => import("@/routes/ManagementRoutes"));
const NotFoundPage = lazy(() => import("@/pages/errors/NotFoundPage"));
const ProfilePortalPage = lazy(() => import("@/pages/profile/ProfilePortalPage"));

const AuthBootstrapGate = ({ children }) => {
    useAuthBootstrap();
    const isInitialized = useAuthStore((state) => state.isInitialized);

    if (!isInitialized) {
        return <LoadingScreen message="Restoring your session..." />;
    }

    return children;
};

const AuthEventBridge = () => {
    useAuthSessionEvents();

    return null;
};

const renderRoutePage = (route) => {
    const Component = route.component;

    return <Component />;
};

const RootRedirect = () => {
    const isAuthenticated = useAuthStore((state) => state.isAuthenticated);

    return (
        <Navigate to={isAuthenticated ? "/dashboard" : "/login"} replace />
    );
};

const AppRouter = () => {
    return (
        <BrowserRouter>
            <AuthEventBridge />
            <AuthBootstrapGate>
                <Suspense fallback={<LoadingScreen />}>
                    <Routes>
                        <Route path="/" element={<RootRedirect />} />

                        <Route element={<GuestRoute />}>
                            <Route element={<AuthLayout />}>
                                {authRoutes.map((route) => (
                                    <Route
                                        key={route.path}
                                        path={route.path}
                                        element={renderRoutePage(route)}
                                    />
                                ))}
                            </Route>
                        </Route>

                        <Route element={<ProtectedRoute />}>
                            <Route path="/profile" element={<DashboardLayout />}>
                                <Route index element={<ProfilePortalPage />} />
                            </Route>
                            <Route
                                path="/dashboard/*"
                                element={<DashboardRoutes />}
                            />
                            <Route
                                path="/management/*"
                                element={<ManagementRoutes />}
                            />
                        </Route>

                        <Route path="*" element={<NotFoundPage />} />
                    </Routes>
                </Suspense>
            </AuthBootstrapGate>
        </BrowserRouter>
    );
};

export default AppRouter;
