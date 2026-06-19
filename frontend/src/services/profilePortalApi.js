import { createApi, fakeBaseQuery } from "@reduxjs/toolkit/query/react";

import apiClient from "@/api/httpClient";
import API_ENDPOINTS from "@/constants/apiEndpoints";
import { parseApiError } from "@/utils/apiError";

const normalizeListPayload = (payload) => {
    if (Array.isArray(payload)) {
        return payload;
    }

    if (Array.isArray(payload?.results)) {
        return payload.results;
    }

    return [];
};

const normalizeError = (error) => {
    const parsed = parseApiError(error);

    return {
        status: parsed.status ?? "CUSTOM_ERROR",
        data: parsed,
    };
};

const detailUrl = (endpoint, id) => `${endpoint}${id}/`;

const pickCurrentMember = (profile, members) => {
    const memberId = profile?.member_id ?? profile?.member?.id;

    if (memberId) {
        const matchedMember = members.find(
            (member) => String(member.id) === String(memberId)
        );

        if (matchedMember) {
            return matchedMember;
        }
    }

    return members[0] ?? null;
};

const buildProfileUpdatePayload = (payload = {}) => {
    const file =
        typeof File !== "undefined" && payload.profile_picture instanceof File
            ? payload.profile_picture
            : null;
    const fields = {
        first_name: payload.first_name ?? "",
        last_name: payload.last_name ?? "",
        phone_number: payload.phone_number ?? "",
        address: payload.address ?? "",
        professional_title: payload.professional_title ?? "",
        bio: payload.bio ?? "",
    };

    if (!file) {
        return fields;
    }

    const formData = new FormData();

    Object.entries(fields).forEach(([key, value]) => {
        formData.append(key, value);
    });
    formData.append("profile_picture", file);

    return formData;
};

const buildDocumentPayload = ({ documentType, file, memberId }) => {
    const formData = new FormData();

    if (memberId) {
        formData.append("member", memberId);
    }

    if (documentType) {
        formData.append("document_type", documentType);
    }

    if (file) {
        formData.append("file", file);
    }

    return formData;
};

export const profilePortalApi = createApi({
    reducerPath: "profilePortalApi",
    baseQuery: fakeBaseQuery(),
    tagTypes: ["ProfilePortal"],
    endpoints: (builder) => ({
        getProfilePortal: builder.query({
            async queryFn() {
                try {
                    const [profileResponse, membersResponse] =
                        await Promise.all([
                            apiClient.get(API_ENDPOINTS.AUTH.PROFILE),
                            apiClient.get(API_ENDPOINTS.MEMBERS.LIST),
                        ]);
                    const profile = profileResponse.data;
                    const members = normalizeListPayload(membersResponse.data);

                    return {
                        data: {
                            profile,
                            members,
                            currentMember: pickCurrentMember(profile, members),
                        },
                    };
                } catch (error) {
                    return { error: normalizeError(error) };
                }
            },
            providesTags: ["ProfilePortal"],
        }),
        updateProfile: builder.mutation({
            async queryFn(payload) {
                try {
                    const response = await apiClient.put(
                        API_ENDPOINTS.AUTH.PROFILE,
                        buildProfileUpdatePayload(payload)
                    );

                    return { data: response.data };
                } catch (error) {
                    return { error: normalizeError(error) };
                }
            },
            invalidatesTags: ["ProfilePortal"],
        }),
        uploadMemberDocument: builder.mutation({
            async queryFn(payload) {
                try {
                    const response = await apiClient.post(
                        API_ENDPOINTS.MEMBERS.DOCUMENTS,
                        buildDocumentPayload(payload)
                    );

                    return { data: response.data };
                } catch (error) {
                    return { error: normalizeError(error) };
                }
            },
            invalidatesTags: ["ProfilePortal"],
        }),
        replaceMemberDocument: builder.mutation({
            async queryFn({ documentId, ...payload }) {
                try {
                    const response = await apiClient.put(
                        detailUrl(API_ENDPOINTS.MEMBERS.DOCUMENTS, documentId),
                        buildDocumentPayload(payload)
                    );

                    return { data: response.data };
                } catch (error) {
                    return { error: normalizeError(error) };
                }
            },
            invalidatesTags: ["ProfilePortal"],
        }),
    }),
});

export const {
    useGetProfilePortalQuery,
    useReplaceMemberDocumentMutation,
    useUpdateProfileMutation,
    useUploadMemberDocumentMutation,
} = profilePortalApi;

export default profilePortalApi;
