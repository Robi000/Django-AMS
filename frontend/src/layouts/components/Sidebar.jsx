import { ChevronLeft, ChevronRight, Landmark } from "lucide-react";

import SidebarItem from "@/layouts/components/SidebarItem";
import { dashboardNavigation } from "@/config/navigation";
import { useAuth } from "@/hooks/useAuth";
import classNames from "@/utils/classNames";
import { filterAuthorizedItems } from "@/utils/permissionUtils";

const Sidebar = ({ collapsed = false, onCollapseToggle, onNavigate }) => {
    const { user } = useAuth();
    const navigation = filterAuthorizedItems(dashboardNavigation, user);
    const collapsedNavigation = navigation.flatMap((section) => section.children ?? section);

    return (
        <aside
            className={classNames(
                "hidden min-h-screen shrink-0 border-r border-gray-200 bg-white transition-[width] duration-200 lg:flex lg:flex-col",
                collapsed ? "w-20" : "w-72"
            )}
            aria-label="Main navigation"
        >
            <div className="flex h-16 items-center justify-between border-b border-gray-200 px-4">
                <div className="flex min-w-0 items-center gap-3">
                    <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-governance text-white">
                        <Landmark size={19} aria-hidden="true" />
                    </div>
                    {!collapsed && (
                        <div className="min-w-0">
                            <p className="truncate text-sm font-bold text-governance">
                                Environmental AMS
                            </p>
                            <p className="truncate text-xs text-gray-500">
                                Governance Portal
                            </p>
                        </div>
                    )}
                </div>
                <button
                    type="button"
                    onClick={onCollapseToggle}
                    className="rounded-md p-1.5 text-gray-500 hover:bg-gray-100 focus:outline-none focus:ring-2 focus:ring-accent/40"
                    aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
                >
                    {collapsed ? (
                        <ChevronRight size={17} aria-hidden="true" />
                    ) : (
                        <ChevronLeft size={17} aria-hidden="true" />
                    )}
                </button>
            </div>

            <nav className="flex-1 space-y-3 overflow-y-auto px-3 py-4">
                {(collapsed ? collapsedNavigation : navigation).map((section) => (
                    <SidebarItem
                        key={section.path ?? section.label}
                        collapsed={collapsed}
                        item={section}
                        onNavigate={onNavigate}
                    />
                ))}
            </nav>
        </aside>
    );
};

export default Sidebar;
