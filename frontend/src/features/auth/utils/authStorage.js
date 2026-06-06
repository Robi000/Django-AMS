import { tokenService } from "@/api/tokenService";

export const authStorage = {
    setTokens({ access, refresh, user }) {
        tokenService.setTokens({ access, refresh, user });
    },
    getAccess() {
        return tokenService.getAccessToken();
    },
    getRefresh() {
        return tokenService.getRefreshToken();
    },
    clear() {
        tokenService.clearTokens();
    },
};

export default authStorage;
