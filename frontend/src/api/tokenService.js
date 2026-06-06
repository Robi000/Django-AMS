import { TOKEN_KEYS } from "@/constants/apiConstants";
import authTokenService from "@/services/authTokenService";
import storageService from "@/services/storageService";

export const tokenService = {
    getAccessToken() {
        return authTokenService.getAccessToken() ?? storageService.getItem(TOKEN_KEYS.ACCESS);
    },
    getRefreshToken() {
        return (
            authTokenService.getRefreshToken() ?? storageService.getItem(TOKEN_KEYS.REFRESH)
        );
    },
    setTokens({ access, refresh, accessToken, refreshToken, user }) {
        const nextAccessToken = accessToken ?? access ?? null;
        const nextRefreshToken = refreshToken ?? refresh ?? null;

        if (nextAccessToken) {
            storageService.setItem(TOKEN_KEYS.ACCESS, nextAccessToken);
        }

        if (nextRefreshToken) {
            storageService.setItem(TOKEN_KEYS.REFRESH, nextRefreshToken);
        }

        authTokenService.setTokens({
            accessToken: nextAccessToken,
            refreshToken: nextRefreshToken,
            user,
        });
    },
    clearTokens() {
        storageService.removeItem(TOKEN_KEYS.ACCESS);
        storageService.removeItem(TOKEN_KEYS.REFRESH);
        authTokenService.clearAuthState();
    },
};

export default tokenService;
