const SkeletonBlock = ({ className = "" }) => (
    <div className={`animate-pulse rounded-md bg-gray-200 ${className}`} />
);

export const PageSkeleton = () => (
    <div className="space-y-5">
        <SkeletonBlock className="h-8 w-64" />
        <SkeletonBlock className="h-24 w-full" />
        <div className="grid gap-4 md:grid-cols-3">
            <SkeletonBlock className="h-28" />
            <SkeletonBlock className="h-28" />
            <SkeletonBlock className="h-28" />
        </div>
    </div>
);

export const SidebarSkeleton = () => (
    <div className="space-y-3 px-3 py-4">
        {Array.from({ length: 8 }).map((_, index) => (
            <SkeletonBlock key={index} className="h-9 w-full" />
        ))}
    </div>
);

export const DashboardCardSkeleton = () => (
    <div className="grid gap-4 md:grid-cols-4">
        {Array.from({ length: 4 }).map((_, index) => (
            <SkeletonBlock key={index} className="h-28" />
        ))}
    </div>
);

export const TableSkeleton = () => (
    <div className="space-y-2 rounded-md border border-gray-200 bg-white p-4">
        {Array.from({ length: 6 }).map((_, index) => (
            <SkeletonBlock key={index} className="h-8 w-full" />
        ))}
    </div>
);

export default PageSkeleton;
