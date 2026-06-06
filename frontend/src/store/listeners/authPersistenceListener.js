import { createListenerMiddleware, isAnyOf } from "@reduxjs/toolkit";

import { tokenService } from "@/api/tokenService";
import {
    logout,
    setCredentials,
    updateUser,
} from "@/store/slices/authSlice";

export const authPersistenceListener = createListenerMiddleware();

authPersistenceListener.startListening({
    matcher: isAnyOf(setCredentials, updateUser),
    effect: (_, listenerApi) => {
        const authState = listenerApi.getState().auth;

        tokenService.setTokens({
            accessToken: authState.accessToken,
            refreshToken: authState.refreshToken,
            user: authState.user,
        });
    },
});

authPersistenceListener.startListening({
    actionCreator: logout,
    effect: () => {
        tokenService.clearTokens();
    },
});
