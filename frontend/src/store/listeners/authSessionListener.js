import { createListenerMiddleware, isAnyOf } from "@reduxjs/toolkit";

import authTokenService from "@/services/authTokenService";
import { logout, setCredentials } from "@/store/slices/authSlice";

const MAX_TIMEOUT_MS = 2147483647;
let logoutTimer = null;

const clearAutoLogout = () => {
    if (logoutTimer) {
        clearTimeout(logoutTimer);
        logoutTimer = null;
    }
};

export const scheduleAutoLogout = (dispatch, accessToken) => {
    clearAutoLogout();

    const expiresAt = authTokenService.getTokenExpiry(accessToken);

    if (!expiresAt) {
        return;
    }

    const timeUntilExpiry = expiresAt - Date.now();

    if (timeUntilExpiry <= 0) {
        dispatch(logout({ reason: "token_expired" }));
        return;
    }

    logoutTimer = setTimeout(() => {
        dispatch(logout({ reason: "token_expired" }));
    }, Math.min(timeUntilExpiry, MAX_TIMEOUT_MS));
};

export const authSessionListener = createListenerMiddleware();

authSessionListener.startListening({
    matcher: isAnyOf(setCredentials),
    effect: (_, listenerApi) => {
        scheduleAutoLogout(
            listenerApi.dispatch,
            listenerApi.getState().auth.accessToken
        );
    },
});

authSessionListener.startListening({
    actionCreator: logout,
    effect: () => {
        clearAutoLogout();
    },
});
