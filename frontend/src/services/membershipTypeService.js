import apiClient from "@/api/httpClient";

const MEMBERSHIP_TYPES_ENDPOINT = "/api/v1/members/types/";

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

const detailUrl = (id) => `${MEMBERSHIP_TYPES_ENDPOINT}${id}/`;

const cleanPayload = (payload = {}) => {
    const requiresPayment = Boolean(payload.requires_payment);
    const feeAmount = requiresPayment ? payload.fee_amount : "0";

    return {
        name: payload.name?.trim(),
        description: payload.description?.trim() ?? "",
        fee_amount: feeAmount,
        validity_period_months: Number(payload.validity_period_months),
        requires_payment: requiresPayment,
        display_order: Number(payload.display_order ?? 0),
        is_active: Boolean(payload.is_active),
    };
};

export const membershipTypeService = {
    async getTypes(params = {}) {
        const response = await apiClient.get(MEMBERSHIP_TYPES_ENDPOINT, { params });
        return normalizeListResponse(response.data);
    },

    async getType(id) {
        const response = await apiClient.get(detailUrl(id));
        return response.data;
    },

    async createType(payload) {
        const response = await apiClient.post(
            MEMBERSHIP_TYPES_ENDPOINT,
            cleanPayload(payload)
        );
        return response.data;
    },

    async updateType(id, payload) {
        const response = await apiClient.patch(detailUrl(id), cleanPayload(payload));
        return response.data;
    },

    async deleteType(id) {
        const response = await apiClient.delete(detailUrl(id));
        return response.data;
    },

    async reactivateType(id) {
        const response = await apiClient.patch(detailUrl(id), { is_active: true });
        return response.data;
    },
};

export default membershipTypeService;
