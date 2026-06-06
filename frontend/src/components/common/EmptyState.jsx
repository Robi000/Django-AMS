import { Inbox } from "lucide-react";

const EmptyState = ({ action, description = "No records are available.", title = "Nothing to show" }) => {
    return (
        <div className="rounded-md border border-dashed border-gray-300 bg-white px-6 py-10 text-center">
            <div className="mx-auto flex h-10 w-10 items-center justify-center rounded-md bg-highlight text-governance">
                <Inbox size={20} aria-hidden="true" />
            </div>
            <h3 className="mt-4 text-base font-semibold text-gray-900">{title}</h3>
            <p className="mx-auto mt-2 max-w-md text-sm leading-6 text-gray-600">
                {description}
            </p>
            {action && <div className="mt-5">{action}</div>}
        </div>
    );
};

export default EmptyState;
