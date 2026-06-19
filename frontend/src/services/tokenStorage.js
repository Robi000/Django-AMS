import {
    AUTH_STORAGE_KEY,
    LEGACY_AUTH_STORAGE_KEYS,
} from "@/constants/authConstants";

const getStorage = (storageName) => {
    if (typeof window === "undefined") {
        return null;
    }

    try {
        return window[storageName];
    } catch {
        return null;
    }
};

const getLocalStorage = () => getStorage("localStorage");
const getSessionStorage = () => getStorage("sessionStorage");

const safeJsonParse = (value) => {
    if (!value) {
        return null;
    }

    try {
        return JSON.parse(value);
    } catch {
        return null;
    }
};

const normalizeSession = (session = {}) => ({
    accessToken: session.accessToken ?? session.access ?? null,
    refreshToken: session.refreshToken ?? session.refresh ?? null,
    user: session.user ?? null,
});

const readLegacySession = () => {
    const storage = getLocalStorage();

    if (!storage) {
        return normalizeSession();
    }

    const storedAuth = safeJsonParse(storage.getItem("environmental_ams.auth"));
    const accessToken =
        storedAuth?.accessToken ??
        storedAuth?.access ??
        storage.getItem("access_token");
    const refreshToken =
        storedAuth?.refreshToken ??
        storedAuth?.refresh ??
        storage.getItem("refresh_token");

    return normalizeSession({
        accessToken,
        refreshToken,
        user: storedAuth?.user ?? null,
    });
};

export const tokenStorage = {
    getSession() {
        const storage = getLocalStorage();

        if (!storage) {
            return normalizeSession();
        }

        const currentSession = normalizeSession(
            safeJsonParse(storage.getItem(AUTH_STORAGE_KEY)) ?? {}
        );

        if (currentSession.accessToken || currentSession.refreshToken) {
            return currentSession;
        }

        return readLegacySession();
    },

    saveSession(session) {
        const storage = getLocalStorage();

        if (!storage) {
            return;
        }

        const normalizedSession = normalizeSession(session);
        storage.setItem(AUTH_STORAGE_KEY, JSON.stringify(normalizedSession));
        this.clearLegacySession();
    },

    updateTokens(tokens) {
        const currentSession = this.getSession();

        this.saveSession({
            ...currentSession,
            accessToken: tokens.accessToken ?? tokens.access ?? currentSession.accessToken,
            refreshToken:
                tokens.refreshToken ?? tokens.refresh ?? currentSession.refreshToken,
        });
    },

    clearLegacySession() {
        const local = getLocalStorage();
        const session = getSessionStorage();

        if (!local && !session) {
            return;
        }

        LEGACY_AUTH_STORAGE_KEYS.forEach((key) => {
            if (key !== AUTH_STORAGE_KEY) {
                local?.removeItem(key);
                session?.removeItem(key);
            }
        });
    },

    clearSession() {
        const local = getLocalStorage();
        const session = getSessionStorage();

        if (!local && !session) {
            return;
        }

        local?.removeItem(AUTH_STORAGE_KEY);
        session?.removeItem(AUTH_STORAGE_KEY);
        this.clearLegacySession();
    },
};

export default tokenStorage;
