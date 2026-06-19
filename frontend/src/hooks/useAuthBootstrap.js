import { useEffect } from "react";

import { refreshAccessToken } from "@/api/httpClient";
import authService from "@/services/authService";
import useAuthStore from "@/store/authStore";
import notify from "@/utils/toast";

export const useAuthBootstrap = () => {
    const accessToken = useAuthStore((state) => state.accessToken);
    const refreshToken = useAuthStore((state) => state.refreshToken);
    const setLoading = useAuthStore((state) => state.setLoading);
    const setInitialized = useAuthStore((state) => state.setInitialized);
    const setUser = useAuthStore((state) => state.setUser);
    const clearSession = useAuthStore((state) => state.clearSession);

    useEffect(() => {
        let isActive = true;

        const restoreSession = async () => {
            setLoading(true);

            if (!accessToken && !refreshToken) {
                if (isActive) {
                    setLoading(false);
                    setInitialized(true);
                }
                return;
            }

            try {
                if (accessToken) {
                    await authService.verifyToken(accessToken);
                } else {
                    await refreshAccessToken();
                }

                const profile = await authService.getProfile();
                setUser(profile);
            } catch {
                try {
                    await refreshAccessToken();
                    const profile = await authService.getProfile();
                    setUser(profile);
                } catch {
                    clearSession();
                    notify.sessionExpired();
                }
            } finally {
                if (isActive) {
                    setLoading(false);
                    setInitialized(true);
                }
            }
        };

        restoreSession();

        return () => {
            isActive = false;
        };
    }, [
        accessToken,
        refreshToken,
        clearSession,
        setInitialized,
        setLoading,
        setUser,
    ]);
};

export default useAuthBootstrap;
