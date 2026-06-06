import { ShieldAlert } from "lucide-react";

const PermissionFallback = ({
    message = "You do not have permission to view this area.",
    title = "Access Restricted",
}) => {
    return (
        <div className="rounded-md border border-amber-200 bg-amber-50 px-5 py-4">
            <div className="flex gap-3">
                <ShieldAlert className="mt-0.5 text-amber-700" size={20} aria-hidden="true" />
                <div>
                    <h3 className="text-sm font-semibold text-amber-900">{title}</h3>
                    <p className="mt-1 text-sm leading-6 text-amber-800">{message}</p>
                </div>
            </div>
        </div>
    );
};

export default PermissionFallback;
