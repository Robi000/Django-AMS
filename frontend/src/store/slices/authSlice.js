import { createSlice } from "@reduxjs/toolkit";

import authTokenService from "@/services/authTokenService";
import {
    getCommitteePosition,
    getUserClass,
    getUserRole,
} from "@/utils/roleUtils";

const persistedAuthState = authTokenService.getAuthState();

const normalizeAuthUser = (user) => {
    if (!user) {
        return null;
    }

    return {
        ...user,
        committee_position: getCommitteePosition(user) || user.committee_position,
        role: getUserRole(user),
        user_class: getUserClass(user),
    };
};

const initialState = {
    user: normalizeAuthUser(persistedAuthState.user),
    accessToken: persistedAuthState.accessToken,
    refreshToken: persistedAuthState.refreshToken,
    isAuthenticated: Boolean(persistedAuthState.accessToken),
    status: "idle",
    error: null,
    logoutReason: null,
};

const authSlice = createSlice({
    name: "auth",
    initialState,
    reducers: {
        setCredentials(state, action) {
            const payload = action.payload ?? {};
            const accessToken = payload.accessToken ?? payload.access ?? null;
            const refreshToken = payload.refreshToken ?? payload.refresh ?? null;

            state.user = normalizeAuthUser(payload.user ?? state.user);
            state.accessToken = accessToken;
            state.refreshToken = refreshToken ?? state.refreshToken;
            state.isAuthenticated = Boolean(accessToken);
            state.status = "authenticated";
            state.error = null;
            state.logoutReason = null;
        },
        updateUser(state, action) {
            state.user = normalizeAuthUser(action.payload);
            state.isAuthenticated = Boolean(state.accessToken);
        },
        setAuthLoading(state) {
            state.status = "loading";
            state.error = null;
        },
        setAuthError(state, action) {
            state.status = "error";
            state.error = action.payload;
        },
        clearAuthError(state) {
            state.error = null;
        },
        logout(state, action) {
            state.user = null;
            state.accessToken = null;
            state.refreshToken = null;
            state.isAuthenticated = false;
            state.status = "idle";
            state.error = null;
            state.logoutReason = action.payload?.reason ?? "manual";
        },
    },
});

export const {
    clearAuthError,
    logout,
    setAuthError,
    setAuthLoading,
    setCredentials,
    updateUser,
} = authSlice.actions;

export const selectAuth = (state) => state.auth;
export const selectAccessToken = (state) => state.auth.accessToken;
export const selectRefreshToken = (state) => state.auth.refreshToken;
export const selectCurrentUser = (state) => state.auth.user;
export const selectIsAuthenticated = (state) => state.auth.isAuthenticated;

export default authSlice.reducer;
