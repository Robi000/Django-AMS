import { ChevronDown } from "lucide-react";
import { useEffect, useState } from "react";
import { NavLink, useLocation } from "react-router-dom";

import classNames from "@/utils/classNames";

const isActiveChild = (item, pathname) =>
    item.children?.some((child) =>
        child.children ? isActiveChild(child, pathname) : pathname === child.path
    );

const SidebarItem = ({ collapsed = false, item, onNavigate }) => {
    const location = useLocation();
    const hasChildren = Boolean(item.children?.length);
    const sectionActive = hasChildren && isActiveChild(item, location.pathname);
    const [open, setOpen] = useState(sectionActive);
    const Icon = item.icon;

    useEffect(() => {
        if (sectionActive) {
            setOpen(true);
        }
    }, [sectionActive]);

    if (hasChildren) {
        return (
            <div>
                <button
                    type="button"
                    onClick={() => setOpen((value) => !value)}
                    className={classNames(
                        "flex w-full items-center justify-between rounded-md px-3 py-2 text-sm font-semibold transition",
                        sectionActive
                            ? "bg-highlight text-governance"
                            : "text-gray-700 hover:bg-gray-50 hover:text-governance",
                        collapsed && "justify-center px-2"
                    )}
                    aria-expanded={open}
                >
                    <span className={classNames("truncate", collapsed && "sr-only")}>
                        {item.label}
                    </span>
                    {!collapsed && (
                        <ChevronDown
                            size={16}
                            className={classNames(
                                "transition-transform",
                                open ? "rotate-180" : "rotate-0"
                            )}
                            aria-hidden="true"
                        />
                    )}
                </button>

                {open && !collapsed && (
                    <div className="mt-1 space-y-1 border-l border-gray-100 pl-2">
                        {item.children.map((child) => (
                            <SidebarItem
                                key={child.path ?? child.label}
                                item={child}
                                onNavigate={onNavigate}
                            />
                        ))}
                    </div>
                )}
            </div>
        );
    }

    return (
        <NavLink
            to={item.path}
            onClick={onNavigate}
            className={({ isActive }) =>
                classNames(
                    "flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium transition focus:outline-none focus:ring-2 focus:ring-accent/40",
                    isActive
                        ? "bg-primary text-white"
                        : "text-gray-700 hover:bg-gray-50 hover:text-governance",
                    collapsed && "justify-center px-2"
                )
            }
            title={collapsed ? item.label : undefined}
        >
            {Icon && <Icon size={17} aria-hidden="true" />}
            <span className={classNames("truncate", collapsed && "sr-only")}>
                {item.label}
            </span>
        </NavLink>
    );
};

export default SidebarItem;
