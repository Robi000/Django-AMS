import { create } from "zustand";

import tokenStorage from "@/services/tokenStorage";

const storedSession = tokenStorage.getSession();

const hasUsableSession = (session) =>
    Boolean(session?.accessToken && session?.refreshToken);

export const useAuthStore = create((set, get) => ({
    user: storedSession.user,
    accessToken: storedSession.accessToken,
    refreshToken: storedSession.refreshToken,
    isAuthenticated: hasUsableSession(storedSession),
    isLoading: false,
    isInitialized: false,

    setLoading(isLoading) {
        set({ isLoading });
    },

    setInitialized(isInitialized) {
        set({ isInitialized });
    },

    setSession(payload = {}) {
        const currentState = get();
        const nextSession = {
            accessToken: payload.accessToken ?? payload.access ?? currentState.accessToken,
            refreshToken:
                payload.refreshToken ?? payload.refresh ?? currentState.refreshToken,
            user: payload.user === undefined ? currentState.user : payload.user,
        };

        tokenStorage.saveSession(nextSession);
        set({
            ...nextSession,
            isAuthenticated: hasUsableSession(nextSession),
            isLoading: false,
        });
    },

    setTokens(tokens = {}) {
        const currentState = get();
        const nextSession = {
            accessToken: tokens.accessToken ?? tokens.access ?? currentState.accessToken,
            refreshToken:
                tokens.refreshToken ?? tokens.refresh ?? currentState.refreshToken,
            user: currentState.user,
        };

        tokenStorage.saveSession(nextSession);
        set({
            ...nextSession,
            isAuthenticated: hasUsableSession(nextSession),
            isLoading: false,
        });
    },

    setUser(user) {
        const currentState = get();
        const nextSession = {
            accessToken: currentState.accessToken,
            refreshToken: currentState.refreshToken,
            user,
        };

        tokenStorage.saveSession(nextSession);
        set({ user });
    },

    clearSession() {
        tokenStorage.clearSession();
        set({
            user: null,
            accessToken: null,
            refreshToken: null,
            isAuthenticated: false,
            isLoading: false,
        });
    },
}));

export const getAuthState = () => useAuthStore.getState();

export default useAuthStore;
