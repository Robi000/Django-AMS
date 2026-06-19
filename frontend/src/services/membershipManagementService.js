import apiClient from "@/api/httpClient";

const MEMBERS_ENDPOINT = "/api/v1/members/";
const RENEWALS_ENDPOINT = "/api/v1/members/renewals/";

const normalizeListResponse = (data) => {
    if (Array.isArray(data)) {
        return {
            count: data.length,
            next: null,
            previous: null,
            results: data,
        };
    }

    if (data && Array.isArray(data.results)) {
        return data;
    }

    return {
        count: 0,
        next: null,
        previous: null,
        results: [],
    };
};

const detailUrl = (endpoint, id) => `${endpoint}${id}/`;

export const membershipManagementService = {
    async getMembers(params = {}) {
        const response = await apiClient.get(MEMBERS_ENDPOINT, { params });
        return normalizeListResponse(response.data);
    },

    async getMember(id) {
        const response = await apiClient.get(detailUrl(MEMBERS_ENDPOINT, id));
        return response.data;
    },

    async getRenewals(params = {}) {
        const response = await apiClient.get(RENEWALS_ENDPOINT, { params });
        return normalizeListResponse(response.data);
    },

    async getRenewal(id) {
        const response = await apiClient.get(detailUrl(RENEWALS_ENDPOINT, id));
        return response.data;
    },
};

export default membershipManagementService;
