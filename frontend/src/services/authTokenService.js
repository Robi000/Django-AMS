import { AUTH_STORAGE_KEY } from "@/constants/apiConstants";
import storageService from "@/services/storageService";

const decodeJwtPayload = (token) => {
    if (!token || typeof token !== "string") {
        return null;
    }

    const [, payload] = token.split(".");

    if (!payload) {
        return null;
    }

    try {
        const base64Payload = payload.replace(/-/g, "+").replace(/_/g, "/");
        const normalizedPayload = base64Payload.padEnd(
            base64Payload.length + ((4 - (base64Payload.length % 4)) % 4),
            "="
        );
        const decodedPayload = globalThis.atob(normalizedPayload);

        return JSON.parse(decodedPayload);
    } catch {
        return null;
    }
};

const normalizeAuthState = (authState = {}) => ({
    accessToken: authState.accessToken ?? authState.access ?? null,
    refreshToken: authState.refreshToken ?? authState.refresh ?? null,
    user: authState.user ?? null,
});

const authTokenService = {
    getAuthState() {
        return normalizeAuthState(storageService.getJson(AUTH_STORAGE_KEY, {}));
    },
    setAuthState(authState) {
        storageService.setJson(AUTH_STORAGE_KEY, normalizeAuthState(authState));
    },
    clearAuthState() {
        storageService.removeItem(AUTH_STORAGE_KEY);
    },
    getAccessToken() {
        return this.getAuthState().accessToken;
    },
    getRefreshToken() {
        return this.getAuthState().refreshToken;
    },
    setTokens({ accessToken, refreshToken, access, refresh, user }) {
        const currentAuthState = this.getAuthState();

        this.setAuthState({
            accessToken: accessToken ?? access ?? currentAuthState.accessToken,
            refreshToken: refreshToken ?? refresh ?? currentAuthState.refreshToken,
            user: user ?? currentAuthState.user,
        });
    },
    getTokenExpiry(token) {
        const payload = decodeJwtPayload(token);

        if (!payload?.exp) {
            return null;
        }

        return payload.exp * 1000;
    },
    isTokenExpired(token) {
        const expiresAt = this.getTokenExpiry(token);

        if (!expiresAt) {
            return false;
        }

        return Date.now() >= expiresAt;
    },
};

export default authTokenService;
