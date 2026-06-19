import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useLogoutMutation } from "@/hooks/useAuthMutations";
import env from "@/config/env";
import useAuthStore from "@/store/authStore";

const getDisplayName = (user) => {
    const fullName = [user?.first_name, user?.last_name]
        .filter(Boolean)
        .join(" ");

    return fullName || user?.email || "User";
};

const getInitials = (name) =>
    name
        .split(" ")
        .filter(Boolean)
        .slice(0, 2)
        .map((part) => part[0])
        .join("")
        .toUpperCase();

const resolveAssetUrl = (value) => {
    if (!value) {
        return "";
    }

    if (/^(https?:|data:|blob:)/i.test(value)) {
        return value;
    }

    if (value.startsWith("/")) {
        return `${env.API_BASE_URL}${value}`;
    }

    return `${env.API_BASE_URL}/${value}`;
};

const UserDropdown = () => {
    const [open, setOpen] = useState(false);
    const wrapperRef = useRef(null);
    const user = useAuthStore((state) => state.user);
    const logoutMutation = useLogoutMutation();
    const navigate = useNavigate();
    const displayName = getDisplayName(user);
    const avatarUrl = resolveAssetUrl(user?.profile_picture);

    useEffect(() => {
        const handlePointerDown = (event) => {
            if (
                wrapperRef.current &&
                !wrapperRef.current.contains(event.target)
            ) {
                setOpen(false);
            }
        };

        const handleKeyDown = (event) => {
            if (event.key === "Escape") {
                setOpen(false);
            }
        };

        document.addEventListener("mousedown", handlePointerDown);
        document.addEventListener("keydown", handleKeyDown);

        return () => {
            document.removeEventListener("mousedown", handlePointerDown);
            document.removeEventListener("keydown", handleKeyDown);
        };
    }, []);

    const handleLogout = async () => {
        try {
            await logoutMutation.mutateAsync();
        } catch {
            // Auth cleanup still runs in the logout mutation onSettled handler.
        } finally {
            setOpen(false);
            navigate("/login", { replace: true });
        }
    };

    return (
        <div className="user-dropdown-wrap" ref={wrapperRef}>
            <button
                className="user-trigger"
                type="button"
                aria-label={`Open user menu for ${displayName}`}
                aria-haspopup="menu"
                aria-expanded={open}
                onClick={() => setOpen((current) => !current)}
            >
                {avatarUrl ? (
                    <span className="user-avatar" aria-hidden="true">
                        <img src={avatarUrl} alt="" />
                    </span>
                ) : (
                    <span className="user-initials" aria-hidden="true">
                        {getInitials(displayName) || "U"}
                    </span>
                )}
                <span className="user-name-text">{displayName}</span>
            </button>

            {open ? (
                <div className="dropdown-menu" role="menu">
                    <button
                        className="dropdown-item"
                        type="button"
                        role="menuitem"
                        onClick={() => {
                            setOpen(false);
                            navigate("/profile");
                        }}
                    >
                        Profile
                    </button>
                    <button
                        className="dropdown-item danger"
                        type="button"
                        role="menuitem"
                        onClick={handleLogout}
                        disabled={logoutMutation.isPending}
                    >
                        {logoutMutation.isPending ? "Logging out..." : "Logout"}
                    </button>
                </div>
            ) : null}
        </div>
    );
};

export default UserDropdown;
