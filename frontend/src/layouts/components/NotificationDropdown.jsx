import { Bell, CheckCheck } from "lucide-react";
import { useMemo, useState } from "react";
import toast from "react-hot-toast";

import classNames from "@/utils/classNames";

const initialNotifications = [
    {
        id: "approval-review",
        title: "Approval queue ready",
        message: "Pending governance decisions will appear here.",
        createdAt: "Today",
        read: false,
    },
    {
        id: "notification-api-placeholder",
        title: "Notification API pending",
        message: "This dropdown is prepared for future backend integration.",
        createdAt: "System",
        read: false,
    },
];

const NotificationDropdown = () => {
    const [open, setOpen] = useState(false);
    const [notifications, setNotifications] = useState(initialNotifications);
    const unreadCount = useMemo(
        () => notifications.filter((item) => !item.read).length,
        [notifications]
    );

    const markAllRead = () => {
        setNotifications((items) =>
            items.map((item) => ({
                ...item,
                read: true,
            }))
        );
        toast.success("Notifications marked as read.");
    };

    return (
        <div className="relative">
            <button
                type="button"
                onClick={() => setOpen((value) => !value)}
                className="relative rounded-md p-2 text-gray-600 hover:bg-gray-100 focus:outline-none focus:ring-2 focus:ring-accent/40"
                aria-label="Open notifications"
                aria-expanded={open}
            >
                <Bell size={20} aria-hidden="true" />
                {unreadCount > 0 && (
                    <span className="absolute right-1 top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-600 px-1 text-[10px] font-semibold text-white">
                        {unreadCount}
                    </span>
                )}
            </button>

            {open && (
                <div className="absolute right-0 z-30 mt-2 w-80 rounded-md border border-gray-200 bg-white shadow-lg">
                    <div className="flex items-center justify-between border-b border-gray-200 px-4 py-3">
                        <div>
                            <p className="text-sm font-semibold text-gray-900">
                                Notifications
                            </p>
                            <p className="text-xs text-gray-500">
                                Local placeholder inbox
                            </p>
                        </div>
                        <button
                            type="button"
                            onClick={markAllRead}
                            className="rounded-md p-1.5 text-gray-500 hover:bg-gray-100 focus:outline-none focus:ring-2 focus:ring-accent/40"
                            aria-label="Mark all notifications as read"
                        >
                            <CheckCheck size={17} aria-hidden="true" />
                        </button>
                    </div>

                    <div className="max-h-80 overflow-y-auto py-1">
                        {notifications.length === 0 ? (
                            <div className="px-4 py-8 text-center text-sm text-gray-500">
                                No notifications.
                            </div>
                        ) : (
                            notifications.map((item) => (
                                <div
                                    key={item.id}
                                    className={classNames(
                                        "border-b border-gray-100 px-4 py-3 last:border-b-0",
                                        item.read ? "bg-white" : "bg-highlight/60"
                                    )}
                                >
                                    <div className="flex items-start justify-between gap-3">
                                        <p className="text-sm font-semibold text-gray-900">
                                            {item.title}
                                        </p>
                                        <span className="shrink-0 text-xs text-gray-500">
                                            {item.createdAt}
                                        </span>
                                    </div>
                                    <p className="mt-1 text-sm leading-5 text-gray-600">
                                        {item.message}
                                    </p>
                                </div>
                            ))
                        )}
                    </div>
                </div>
            )}
        </div>
    );
};

export default NotificationDropdown;
