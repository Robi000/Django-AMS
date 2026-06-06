import { ChevronRight } from "lucide-react";
import { Link, useLocation } from "react-router-dom";

import { routeConfig } from "@/routes/routeConfig";

const routeLabelMap = new Map(
    routeConfig.map((route) => [route.path, route.pageProps?.title ?? route.label])
);

const formatSegment = (segment) =>
    segment
        .split("-")
        .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
        .join(" ");

const getBreadcrumbLabel = (path, segment) =>
    routeLabelMap.get(path) ?? formatSegment(segment);

const Breadcrumbs = () => {
    const location = useLocation();
    const segments = location.pathname.split("/").filter(Boolean);

    if (!segments.length) {
        return (
            <nav className="text-sm text-gray-500" aria-label="Breadcrumb">
                <span className="font-medium text-gray-700">Dashboard</span>
            </nav>
        );
    }

    return (
        <nav className="flex flex-wrap items-center gap-1 text-sm text-gray-500" aria-label="Breadcrumb">
            <Link to="/" className="rounded-sm hover:text-accent focus:outline-none focus:ring-2 focus:ring-accent/40">
                Dashboard
            </Link>
            {segments.map((segment, index) => {
                const path = `/${segments.slice(0, index + 1).join("/")}`;
                const isLast = index === segments.length - 1;

                return (
                    <span key={path} className="flex items-center gap-1">
                        <ChevronRight size={14} aria-hidden="true" />
                        {isLast ? (
                            <span className="font-medium text-gray-700">
                                {getBreadcrumbLabel(path, segment)}
                            </span>
                        ) : (
                            <Link
                                to={path}
                                className="rounded-sm hover:text-accent focus:outline-none focus:ring-2 focus:ring-accent/40"
                            >
                                {getBreadcrumbLabel(path, segment)}
                            </Link>
                        )}
                    </span>
                );
            })}
        </nav>
    );
};

export default Breadcrumbs;
