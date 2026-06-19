import { useEffect } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";

import { AUTH_EVENTS } from "@/constants/authConstants";
import useAuthStore from "@/store/authStore";
import notify from "@/utils/toast";

export const useAuthSessionEvents = () => {
    const clearSession = useAuthStore((state) => state.clearSession);
    const navigate = useNavigate();
    const queryClient = useQueryClient();

    useEffect(() => {
        const handleSessionExpired = () => {
            clearSession();
            queryClient.clear();
            notify.sessionExpired();
            navigate("/login", { replace: true });
        };

        const handleRefreshFailed = () => {
            clearSession();
            queryClient.clear();
            notify.refreshFailed();
            navigate("/login", { replace: true });
        };

        window.addEventListener(AUTH_EVENTS.SESSION_EXPIRED, handleSessionExpired);
        window.addEventListener(AUTH_EVENTS.REFRESH_FAILED, handleRefreshFailed);

        return () => {
            window.removeEventListener(
                AUTH_EVENTS.SESSION_EXPIRED,
                handleSessionExpired
            );
            window.removeEventListener(AUTH_EVENTS.REFRESH_FAILED, handleRefreshFailed);
        };
    }, [clearSession, navigate, queryClient]);
};

export default useAuthSessionEvents;
