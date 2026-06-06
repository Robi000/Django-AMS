import { Suspense } from "react";
import { BrowserRouter, Route, Routes } from "react-router-dom";

import AuthLayout from "@/layouts/AuthLayout";
import MainLayout from "@/layouts/MainLayout";
import PublicLayout from "@/layouts/PublicLayout";
import NotFoundPage from "@/pages/errors/NotFoundPage";
import CommitteeGuard from "@/routes/CommitteeGuard";
import PermissionGuard from "@/routes/PermissionGuard";
import ProtectedRoute from "@/routes/ProtectedRoute";
import RoleGuard from "@/routes/RoleGuard";
import {
    authRoutes,
    protectedRoutes,
    publicRoutes,
} from "@/routes/routeConfig";

const PageLoader = () => (
    <div className="flex min-h-screen items-center justify-center bg-[#FFF2CC] text-sm font-medium text-gray-700">
        Loading...
    </div>
);

const renderRoutePage = (route) => {
    const Component = route.component;
    let element = <Component {...(route.pageProps ?? {})} />;

    if (route.requiredPermissions?.length) {
        element = (
            <PermissionGuard requiredPermissions={route.requiredPermissions}>
                {element}
            </PermissionGuard>
        );
    }

    if (route.committeeOnly) {
        element = <CommitteeGuard>{element}</CommitteeGuard>;
    }

    if (route.allowedRoles?.length) {
        element = (
            <RoleGuard allowedRoles={route.allowedRoles}>{element}</RoleGuard>
        );
    }

    return element;
};

const AppRouter = () => {
    return (
        <BrowserRouter>
            <Suspense fallback={<PageLoader />}>
                <Routes>
                    <Route element={<AuthLayout />}>
                        {authRoutes.map((route) => (
                            <Route
                                key={route.path}
                                path={route.path}
                                element={renderRoutePage(route)}
                            />
                        ))}
                    </Route>

                    <Route element={<PublicLayout />}>
                        {publicRoutes.map((route) => (
                            <Route
                                key={route.path}
                                path={route.path}
                                element={renderRoutePage(route)}
                            />
                        ))}
                    </Route>

                    <Route
                        element={
                            <ProtectedRoute>
                                <MainLayout />
                            </ProtectedRoute>
                        }
                    >
                        {protectedRoutes.map((route) => (
                            <Route
                                key={route.path}
                                path={route.path}
                                element={renderRoutePage(route)}
                            />
                        ))}
                    </Route>

                    <Route path="*" element={<NotFoundPage />} />
                </Routes>
            </Suspense>
        </BrowserRouter>
    );
};

export default AppRouter;
