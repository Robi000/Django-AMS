import { Landmark, X } from "lucide-react";

import SidebarItem from "@/layouts/components/SidebarItem";
import { dashboardNavigation } from "@/config/navigation";
import { useAuth } from "@/hooks/useAuth";
import classNames from "@/utils/classNames";
import { filterAuthorizedItems } from "@/utils/permissionUtils";

const MobileDrawer = ({ open = false, onClose }) => {
    const { user } = useAuth();
    const navigation = filterAuthorizedItems(dashboardNavigation, user);

    return (
        <>
            <div
                className={classNames(
                    "fixed inset-0 z-40 bg-black/30 transition-opacity lg:hidden",
                    open ? "opacity-100" : "pointer-events-none opacity-0"
                )}
                onClick={onClose}
                role="presentation"
            />
            <aside
                className={classNames(
                    "fixed inset-y-0 left-0 z-50 flex w-80 max-w-[85vw] flex-col border-r border-gray-200 bg-white transition-transform duration-200 lg:hidden",
                    open ? "translate-x-0" : "-translate-x-full"
                )}
                aria-label="Mobile navigation"
                aria-hidden={!open}
            >
                <div className="flex h-16 items-center justify-between border-b border-gray-200 px-4">
                    <div className="flex items-center gap-3">
                        <div className="flex h-9 w-9 items-center justify-center rounded-md bg-governance text-white">
                            <Landmark size={19} aria-hidden="true" />
                        </div>
                        <div>
                            <p className="text-sm font-bold text-governance">
                                Environmental AMS
                            </p>
                            <p className="text-xs text-gray-500">
                                Governance Portal
                            </p>
                        </div>
                    </div>
                    <button
                        type="button"
                        onClick={onClose}
                        className="rounded-md p-2 text-gray-500 hover:bg-gray-100 focus:outline-none focus:ring-2 focus:ring-accent/40"
                        aria-label="Close navigation"
                    >
                        <X size={18} aria-hidden="true" />
                    </button>
                </div>

                <nav className="flex-1 space-y-3 overflow-y-auto px-3 py-4">
                    {navigation.map((section) => (
                        <SidebarItem
                            key={section.label}
                            item={section}
                            onNavigate={onClose}
                        />
                    ))}
                </nav>
            </aside>
        </>
    );
};

export default MobileDrawer;
