import { Menu, Search } from "lucide-react";

import Breadcrumbs from "@/layouts/components/Breadcrumbs";
import NotificationDropdown from "@/layouts/components/NotificationDropdown";
import UserMenu from "@/layouts/components/UserMenu";

const Header = ({ onMenuClick }) => {
    return (
        <header className="sticky top-0 z-30 border-b border-gray-200 bg-white">
            <div className="flex h-16 items-center gap-3 px-4 lg:px-6">
                <button
                    type="button"
                    onClick={onMenuClick}
                    className="rounded-md p-2 text-gray-600 hover:bg-gray-100 focus:outline-none focus:ring-2 focus:ring-accent/40 lg:hidden"
                    aria-label="Open navigation"
                >
                    <Menu size={22} aria-hidden="true" />
                </button>

                <div className="min-w-0 flex-1">
                    <Breadcrumbs />
                </div>

                <div className="hidden w-64 items-center gap-2 rounded-md border border-gray-200 bg-white px-3 py-2 text-sm text-gray-500 xl:flex">
                    <Search size={16} aria-hidden="true" />
                    <span>Search placeholder</span>
                </div>

                <NotificationDropdown />
                <UserMenu />
            </div>
        </header>
    );
};

export default Header;
