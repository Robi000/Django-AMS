import { useShallow } from "zustand/react/shallow";

import useAuthStore from "@/store/authStore";

export const useAuth = () => {
    return useAuthStore(
        useShallow((state) => ({
            user: state.user,
            accessToken: state.accessToken,
            refreshToken: state.refreshToken,
            isAuthenticated: state.isAuthenticated,
            isLoading: state.isLoading,
            isInitialized: state.isInitialized,
            setSession: state.setSession,
            setTokens: state.setTokens,
            setUser: state.setUser,
            clearSession: state.clearSession,
        }))
    );
};

export default useAuth;
