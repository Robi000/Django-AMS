import { useCallback } from "react";
import { useDispatch, useSelector } from "react-redux";

import { authStorage } from "@/features/auth/utils/authStorage";
import {
    logout,
    selectAuth,
    setCredentials,
    updateUser,
} from "@/store/slices/authSlice";

const normalizeAuthPayload = (payload = {}) => ({
    accessToken: payload.accessToken ?? payload.access ?? null,
    refreshToken: payload.refreshToken ?? payload.refresh ?? null,
    user: payload.user ?? null,
});

export const useAuth = () => {
    const dispatch = useDispatch();
    const auth = useSelector(selectAuth);

    const persistSession = useCallback(
        (payload) => {
            const normalizedPayload = normalizeAuthPayload(payload);

            authStorage.setTokens({
                access: normalizedPayload.accessToken,
                refresh: normalizedPayload.refreshToken,
                user: normalizedPayload.user,
            });

            dispatch(setCredentials(normalizedPayload));
        },
        [dispatch]
    );

    const clearSession = useCallback(
        (reason = "manual") => {
            authStorage.clear();
            dispatch(logout({ reason }));
        },
        [dispatch]
    );

    const setProfile = useCallback(
        (user) => {
            dispatch(updateUser(user));
        },
        [dispatch]
    );

    return {
        ...auth,
        clearSession,
        persistSession,
        setProfile,
    };
};

export default useAuth;
