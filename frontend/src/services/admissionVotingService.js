import apiClient from "@/api/httpClient";

const APPLICATIONS_ENDPOINT = "/api/v1/members/applications/";
const VOTE_ENDPOINT = "/api/v1/approvals/vote/";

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

const detailUrl = (id) => `${APPLICATIONS_ENDPOINT}${id}/`;

export const getApprovalRequestId = (application) => {
    if (application?.approval_request) {
        return application.approval_request?.id || application.approval_request;
    }

    if (application?.approval_request_id) {
        return application.approval_request_id;
    }

    if (
        Array.isArray(application?.approval_requests) &&
        application.approval_requests.length > 0
    ) {
        return application.approval_requests[0]?.id || application.approval_requests[0];
    }

    if (Array.isArray(application?.approvals) && application.approvals.length > 0) {
        return application.approvals[0]?.id || application.approvals[0];
    }

    if (application?.approval?.id) {
        return application.approval.id;
    }

    return null;
};

const cleanVotePayload = (payload = {}) => ({
    approval_request: payload.approval_request,
    decision: payload.decision,
    comments: typeof payload.comments === "string" ? payload.comments.trim() : "",
});

export const admissionVotingService = {
    async getApplications(params = {}) {
        const response = await apiClient.get(APPLICATIONS_ENDPOINT, { params });
        return normalizeListResponse(response.data);
    },

    async getApplication(id) {
        const response = await apiClient.get(detailUrl(id));
        return response.data;
    },

    async submitVote(payload) {
        const response = await apiClient.post(VOTE_ENDPOINT, cleanVotePayload(payload));
        return response.data;
    },
};

export default admissionVotingService;
