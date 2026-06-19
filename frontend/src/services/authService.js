import apiClient, { publicApiClient } from "@/api/httpClient";
import API_ENDPOINTS from "@/constants/apiEndpoints";
import { getAuthState } from "@/store/authStore";

const unwrapData = (response) => response.data;

const normalizeAuthenticatedUser = (payload) => {
    if (!payload) {
        return null;
    }

    const { user: nestedUser, ...userFields } = payload;
    const mergedUser =
        nestedUser && typeof nestedUser === "object"
            ? { ...nestedUser, ...userFields }
            : { ...userFields };
    const committeePosition =
        mergedUser.committee_position ??
        mergedUser.committee_profile?.position ??
        null;
    const isSuperUser = Boolean(
        mergedUser.is_superuser || mergedUser.is_super_admin
    );
    const isCommitteeMember = Boolean(mergedUser.is_committee_member);
    const isCommitteeActive =
        mergedUser.is_committee_active ??
        Boolean(isCommitteeMember && mergedUser.committee_profile?.is_active);
    const role =
        mergedUser.role ??
        (isSuperUser
            ? "super_admin"
            : isCommitteeMember && isCommitteeActive !== false
              ? "committee"
              : mergedUser.is_member || mergedUser.is_active_member
                ? "member"
                : "guest");

    return {
        ...mergedUser,
        role,
        is_superuser: isSuperUser,
        is_super_admin: isSuperUser,
        is_committee_member: isCommitteeMember,
        is_committee_active: isCommitteeActive,
        committee_position: committeePosition,
    };
};

const normalizeAuthResponse = (data) => ({
    ...data,
    user: normalizeAuthenticatedUser(data?.user),
});

export const authService = {
    async login(credentials) {
        return publicApiClient
            .post(API_ENDPOINTS.AUTH.LOGIN, credentials)
            .then(unwrapData)
            .then(normalizeAuthResponse);
    },

    async register(payload) {
        return publicApiClient
            .post(API_ENDPOINTS.AUTH.REGISTER, payload)
            .then(unwrapData);
    },

    async requestPasswordReset(payload) {
        return publicApiClient
            .post(API_ENDPOINTS.AUTH.PASSWORD_RESET_REQUEST, payload)
            .then(unwrapData);
    },

    async verifyToken(token) {
        return publicApiClient
            .post(API_ENDPOINTS.AUTH.TOKEN_VERIFY, { token })
            .then(unwrapData);
    },

    async getProfile() {
        return apiClient
            .get(API_ENDPOINTS.AUTH.PROFILE)
            .then(unwrapData)
            .then(normalizeAuthenticatedUser);
    },

    async refreshToken(refresh) {
        return publicApiClient
            .post(API_ENDPOINTS.AUTH.TOKEN_REFRESH, { refresh })
            .then(unwrapData);
    },

    async logout() {
        const { refreshToken } = getAuthState();

        return apiClient
            .post(API_ENDPOINTS.AUTH.LOGOUT, { refresh: refreshToken })
            .then(unwrapData);
    },
};

export { normalizeAuthenticatedUser };

export default authService;
