import { useMemo } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";

import { DASHBOARD_NAV_ITEMS } from "@/constants/dashboardNavigation";
import useAuthStore from "@/store/authStore";
import useUiStore from "@/store/uiStore";
import {
    canManageMembershipTypes,
    canVoteOnApprovals,
} from "@/utils/governanceAccess";

const Sidebar = () => {
    const location = useLocation();
    const closeMobileSidebar = useUiStore((state) => state.closeMobileSidebar);
    const sidebarCollapsed = useUiStore((state) => state.sidebarCollapsed);
    const toggleSidebarCollapsed = useUiStore(
        (state) => state.toggleSidebarCollapsed
    );
    const user = useAuthStore((state) => state.user);
    const canAccessMembershipManagement = canManageMembershipTypes(user);
    const canAccessApprovals = canVoteOnApprovals(user);
    const visibleNavItems = useMemo(
        () =>
            DASHBOARD_NAV_ITEMS.filter((item) => {
                if (item.memberSelfService) {
                    return !canAccessApprovals;
                }

                if (item.membershipManagementOnly) {
                    return canAccessMembershipManagement;
                }

                if (item.approvalVotingOnly) {
                    return canAccessApprovals;
                }

                if (item.governanceOnly) {
                    return canAccessMembershipManagement;
                }

                return true;
            }),
        [canAccessApprovals, canAccessMembershipManagement]
    );

    const isItemActive = (item, isActive) => {
        if (item.path === "/management/membership") {
            return location.pathname.startsWith("/management");
        }

        return isActive;
    };

    return (
        <aside className="dashboard-sidebar" aria-label="Dashboard navigation">
            <div className="sidebar-header">
                <Link
                    className="sidebar-brand"
                    to="/dashboard"
                    onClick={closeMobileSidebar}
                    aria-label="Dashboard home"
                >
                    <span className="brand-emblem">AMS</span>
                    <span className="brand-text">
                        <strong>Association MS</strong>
                        <span>Member Services</span>
                    </span>
                </Link>
            </div>

            <nav className="sidebar-nav" aria-label="Main modules">
                <ul className="sidebar-nav-list">
                    {visibleNavItems.map((item) => (
                        <li key={item.path}>
                            <NavLink
                                className={({ isActive }) =>
                                    isItemActive(item, isActive)
                                        ? "sidebar-link active"
                                        : "sidebar-link"
                                }
                                end={item.end}
                                to={item.path}
                                title={item.label}
                                onClick={closeMobileSidebar}
                            >
                                <span className="nav-short" aria-hidden="true">
                                    {item.shortLabel}
                                </span>
                                <span className="nav-label">{item.label}</span>
                            </NavLink>
                        </li>
                    ))}
                </ul>
            </nav>

            <div className="sidebar-footer">
                <button
                    className="sidebar-collapse-button"
                    type="button"
                    aria-label={
                        sidebarCollapsed
                            ? "Expand dashboard sidebar"
                            : "Collapse dashboard sidebar"
                    }
                    onClick={toggleSidebarCollapsed}
                >
                    <span aria-hidden="true">{sidebarCollapsed ? ">" : "<"}</span>
                    <span className="sidebar-footer-text">
                        {sidebarCollapsed ? "Expand" : "Collapse"}
                    </span>
                </button>
            </div>
        </aside>
    );
};

export default Sidebar;
