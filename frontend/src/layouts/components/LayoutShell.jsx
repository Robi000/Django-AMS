import { useState } from "react";
import { Outlet } from "react-router-dom";

import Header from "@/layouts/components/Header";
import MobileDrawer from "@/layouts/components/MobileDrawer";
import Sidebar from "@/layouts/components/Sidebar";
import classNames from "@/utils/classNames";

const LayoutShell = () => {
    const [mobileOpen, setMobileOpen] = useState(false);
    const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

    return (
        <div className="min-h-screen bg-white lg:flex">
            <Sidebar
                collapsed={sidebarCollapsed}
                onCollapseToggle={() => setSidebarCollapsed((value) => !value)}
            />
            <MobileDrawer
                open={mobileOpen}
                onClose={() => setMobileOpen(false)}
            />

            <div className="flex min-w-0 flex-1 flex-col bg-white">
                <Header onMenuClick={() => setMobileOpen(true)} />
                <main
                    className={classNames(
                        "flex-1 bg-white px-4 py-5 sm:px-6 lg:px-8",
                        "mx-auto w-full max-w-screen-2xl"
                    )}
                >
                    <Outlet />
                </main>
            </div>
        </div>
    );
};

export default LayoutShell;
