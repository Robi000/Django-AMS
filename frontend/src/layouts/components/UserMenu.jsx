import { LogOut, Settings, User } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { useLogoutMutation } from "@/features/auth/api/authApi";
import { useAuth } from "@/hooks/useAuth";
import { useRole } from "@/hooks/useRole";
import classNames from "@/utils/classNames";

const UserMenu = () => {
    const [open, setOpen] = useState(false);
    const navigate = useNavigate();
    const { clearSession, refreshToken, user } = useAuth();
    const { committeePosition, roleLabel } = useRole();
    const [logoutUser, { isLoading }] = useLogoutMutation();

    const initials = (user?.email ?? "U").slice(0, 1).toUpperCase();

    const handleLogout = async () => {
        try {
            if (refreshToken) {
                await logoutUser({ refresh: refreshToken }).unwrap();
            }
        } finally {
            clearSession("manual");
            navigate("/login", { replace: true });
        }
    };

    return (
        <div className="relative">
            <button
                type="button"
                onClick={() => setOpen((value) => !value)}
                className="flex items-center gap-2 rounded-md p-1.5 hover:bg-gray-100 focus:outline-none focus:ring-2 focus:ring-accent/40"
                aria-label="Open user menu"
                aria-expanded={open}
            >
                <span className="flex h-8 w-8 items-center justify-center rounded-full bg-governance text-sm font-semibold text-white">
                    {initials}
                </span>
                <span className="hidden text-left md:block">
                    <span className="block max-w-44 truncate text-sm font-medium text-gray-900">
                        {user?.email ?? "Authenticated User"}
                    </span>
                    <span className="block text-xs text-gray-500">{roleLabel}</span>
                </span>
            </button>

            {open && (
                <div className="absolute right-0 z-30 mt-2 w-72 rounded-md border border-gray-200 bg-white shadow-lg">
                    <div className="border-b border-gray-200 px-4 py-3">
                        <p className="truncate text-sm font-semibold text-gray-900">
                            {user?.email ?? "Authenticated User"}
                        </p>
                        <div className="mt-2 flex flex-wrap gap-2">
                            <span className="rounded-full bg-highlight px-2.5 py-1 text-xs font-medium text-governance">
                                {roleLabel}
                            </span>
                            {committeePosition && (
                                <span className="rounded-full bg-gray-100 px-2.5 py-1 text-xs font-medium text-gray-700">
                                    {committeePosition}
                                </span>
                            )}
                        </div>
                    </div>

                    <div className="py-1">
                        <button
                            type="button"
                            className="flex w-full items-center gap-2 px-4 py-2 text-left text-sm text-gray-700 hover:bg-gray-50"
                        >
                            <User size={16} aria-hidden="true" />
                            Profile
                        </button>
                        <button
                            type="button"
                            className="flex w-full items-center gap-2 px-4 py-2 text-left text-sm text-gray-700 hover:bg-gray-50"
                        >
                            <Settings size={16} aria-hidden="true" />
                            Settings
                        </button>
                        <button
                            type="button"
                            onClick={handleLogout}
                            disabled={isLoading}
                            className={classNames(
                                "flex w-full items-center gap-2 px-4 py-2 text-left text-sm text-red-700 hover:bg-red-50",
                                isLoading && "cursor-not-allowed opacity-70"
                            )}
                        >
                            <LogOut size={16} aria-hidden="true" />
                            {isLoading ? "Logging out..." : "Logout"}
                        </button>
                    </div>
                </div>
            )}
        </div>
    );
};

export default UserMenu;
