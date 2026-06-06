import { Landmark, Menu, X } from "lucide-react";
import { useState } from "react";
import { Link, NavLink, Outlet } from "react-router-dom";

import Footer from "@/layouts/components/Footer";
import { publicNavigation } from "@/config/navigation";
import classNames from "@/utils/classNames";

const PublicLayout = () => {
    const [open, setOpen] = useState(false);
    const navigation = publicNavigation.filter((item) => !item.protected);

    return (
        <div className="flex min-h-screen flex-col bg-white">
            <header className="border-b border-gray-200 bg-white px-4">
                <div className="mx-auto flex h-16 max-w-7xl items-center justify-between">
                    <Link
                        to="/"
                        className="flex items-center gap-3 rounded-sm font-bold text-governance focus:outline-none focus:ring-2 focus:ring-accent/40"
                    >
                        <span className="flex h-9 w-9 items-center justify-center rounded-md bg-governance text-white">
                            <Landmark size={19} aria-hidden="true" />
                        </span>
                        <span>Environmental AMS</span>
                    </Link>

                    <nav className="hidden items-center gap-1 md:flex">
                        {navigation.map((item) => (
                            <NavLink
                                key={item.path}
                                to={item.path}
                                className={({ isActive }) =>
                                    classNames(
                                        "rounded-md px-3 py-2 text-sm font-medium transition focus:outline-none focus:ring-2 focus:ring-accent/40",
                                        isActive
                                            ? "bg-highlight text-governance"
                                            : "text-gray-600 hover:text-accent"
                                    )
                                }
                            >
                                {item.label}
                            </NavLink>
                        ))}
                    </nav>

                    <button
                        type="button"
                        onClick={() => setOpen((value) => !value)}
                        className="rounded-md p-2 text-gray-600 hover:bg-gray-100 focus:outline-none focus:ring-2 focus:ring-accent/40 md:hidden"
                        aria-label="Toggle public navigation"
                        aria-expanded={open}
                    >
                        {open ? (
                            <X size={20} aria-hidden="true" />
                        ) : (
                            <Menu size={20} aria-hidden="true" />
                        )}
                    </button>
                </div>

                {open && (
                    <nav className="mx-auto max-w-7xl space-y-1 border-t border-gray-100 py-3 md:hidden">
                        {navigation.map((item) => (
                            <NavLink
                                key={item.path}
                                to={item.path}
                                onClick={() => setOpen(false)}
                                className={({ isActive }) =>
                                    classNames(
                                        "block rounded-md px-3 py-2 text-sm font-medium",
                                        isActive
                                            ? "bg-highlight text-governance"
                                            : "text-gray-600 hover:bg-gray-50"
                                    )
                                }
                            >
                                {item.label}
                            </NavLink>
                        ))}
                    </nav>
                )}
            </header>

            <main className="flex-1 px-4 py-8">
                <Outlet />
            </main>
            <Footer />
        </div>
    );
};

export default PublicLayout;
