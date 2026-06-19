import { Outlet, useLocation } from "react-router-dom";

import Sidebar from "@/components/dashboard/Sidebar";
import Topbar from "@/components/dashboard/Topbar";
import { DASHBOARD_PAGE_TITLES } from "@/constants/dashboardNavigation";
import useUiStore from "@/store/uiStore";
import "@/layouts/DashboardLayout.css";

const DashboardLayout = () => {
    const location = useLocation();
    const mobileSidebarOpen = useUiStore((state) => state.mobileSidebarOpen);
    const sidebarCollapsed = useUiStore((state) => state.sidebarCollapsed);
    const closeMobileSidebar = useUiStore((state) => state.closeMobileSidebar);
    const pageTitle = DASHBOARD_PAGE_TITLES[location.pathname] ?? "Dashboard";

    return (
        <div
            className={[
                "dashboard-shell",
                sidebarCollapsed ? "sidebar-collapsed" : "",
                mobileSidebarOpen ? "mobile-sidebar-open" : "",
            ]
                .filter(Boolean)
                .join(" ")}
        >
            <Sidebar />
            <button
                className="sidebar-overlay"
                type="button"
                aria-label="Close navigation"
                onClick={closeMobileSidebar}
            />
            <div className="dashboard-workspace">
                <Topbar title={pageTitle} />
                <main className="dashboard-main" id="dashboard-content">
                    <Outlet />
                </main>
            </div>
        </div>
    );
};

export default DashboardLayout;
