import apiClient from "@/api/httpClient";

const APPLICATIONS_ENDPOINT = "/api/v1/members/applications/";
const DOCUMENTS_ENDPOINT = "/api/v1/members/documents/";
const MEMBERSHIP_TYPES_ENDPOINT = "/api/v1/members/types/";

export const DOCUMENT_UPLOAD_FIELDS = {
    application: "application",
    documentType: "document_type",
    title: "title",
    description: "description",
    file: "file",
};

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

const cleanApplicationPayload = (payload = {}) => {
    const cleanPayload = {};

    if (payload.membership_type) {
        cleanPayload.membership_type = payload.membership_type;
    }

    if (
        Object.prototype.hasOwnProperty.call(
            payload,
            "professional_background"
        ) &&
        typeof payload.professional_background === "string"
    ) {
        cleanPayload.professional_background =
            payload.professional_background.trim();
    }

    return cleanPayload;
};

const buildDocumentFormData = (payload = {}) => {
    const formData = new FormData();
    const fields = DOCUMENT_UPLOAD_FIELDS;
    const applicationId = payload.applicationId ?? payload.application;
    const documentType = payload.documentType ?? payload.document_type;
    const title = payload.title?.trim();
    const description = payload.description?.trim();

    if (applicationId) {
        formData.append(fields.application, applicationId);
    }

    if (title) {
        formData.append(fields.title, title);
    }

    if (documentType) {
        formData.append(fields.documentType, documentType);
    }

    if (description) {
        formData.append(fields.description, description);
    }

    if (payload.file) {
        formData.append(fields.file, payload.file);
    }

    return formData;
};

export const membershipApplicationService = {
    async getApplications(params = {}) {
        const response = await apiClient.get(APPLICATIONS_ENDPOINT, { params });
        return normalizeListResponse(response.data);
    },

    async getApplication(id) {
        const response = await apiClient.get(detailUrl(APPLICATIONS_ENDPOINT, id));
        return response.data;
    },

    async createApplication(payload) {
        const response = await apiClient.post(
            APPLICATIONS_ENDPOINT,
            cleanApplicationPayload(payload)
        );
        return response.data;
    },

    async updateApplication(id, payload) {
        const response = await apiClient.put(
            detailUrl(APPLICATIONS_ENDPOINT, id),
            cleanApplicationPayload(payload)
        );
        return response.data;
    },

    async partialUpdateApplication(id, payload) {
        const response = await apiClient.patch(
            detailUrl(APPLICATIONS_ENDPOINT, id),
            cleanApplicationPayload(payload)
        );
        return response.data;
    },

    async deleteApplication(id) {
        const response = await apiClient.delete(detailUrl(APPLICATIONS_ENDPOINT, id));
        return response.data;
    },

    async getMembershipTypes(params = {}) {
        const response = await apiClient.get(MEMBERSHIP_TYPES_ENDPOINT, {
            params: {
                is_active: true,
                ordering: "display_order,name",
                ...params,
            },
        });
        return normalizeListResponse(response.data);
    },

    async getDocuments(params = {}) {
        const response = await apiClient.get(DOCUMENTS_ENDPOINT, { params });
        return normalizeListResponse(response.data);
    },

    async getDocument(id) {
        const response = await apiClient.get(detailUrl(DOCUMENTS_ENDPOINT, id));
        return response.data;
    },

    async uploadDocument(payload) {
        const response = await apiClient.post(
            DOCUMENTS_ENDPOINT,
            buildDocumentFormData(payload)
        );
        return response.data;
    },

    async updateDocument(id, payload) {
        const response = await apiClient.put(
            detailUrl(DOCUMENTS_ENDPOINT, id),
            buildDocumentFormData(payload)
        );
        return response.data;
    },

    async partialUpdateDocument(id, payload) {
        const response = await apiClient.patch(
            detailUrl(DOCUMENTS_ENDPOINT, id),
            buildDocumentFormData(payload)
        );
        return response.data;
    },

    async deleteDocument(id) {
        const response = await apiClient.delete(detailUrl(DOCUMENTS_ENDPOINT, id));
        return response.data;
    },
};

export default membershipApplicationService;
