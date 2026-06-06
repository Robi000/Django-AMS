import { apiSlice } from "@/api/apiSlice";
import API_ENDPOINTS from "@/api/endpoints";

export const authApi = apiSlice.injectEndpoints({
    endpoints: (builder) => ({
        login: builder.mutation({
            query: (data) => ({
                url: API_ENDPOINTS.AUTH.LOGIN,
                method: "POST",
                data,
            }),
            invalidatesTags: ["Auth"],
        }),

        register: builder.mutation({
            query: (data) => ({
                url: API_ENDPOINTS.AUTH.REGISTER,
                method: "POST",
                data,
            }),
            invalidatesTags: ["Auth"],
        }),

        logout: builder.mutation({
            query: (data) => ({
                url: API_ENDPOINTS.AUTH.LOGOUT,
                method: "POST",
                data,
            }),
            invalidatesTags: ["Auth"],
        }),

        getProfile: builder.query({
            query: () => ({
                url: API_ENDPOINTS.AUTH.PROFILE,
                method: "GET",
            }),
            providesTags: ["Auth"],
        }),

        refreshToken: builder.mutation({
            query: (data) => ({
                url: API_ENDPOINTS.AUTH.REFRESH,
                method: "POST",
                data,
            }),
        }),

        forgotPassword: builder.mutation({
            query: (data) => ({
                url: API_ENDPOINTS.AUTH.PASSWORD_RESET_REQUEST,
                method: "POST",
                data,
            }),
        }),

        resetPassword: builder.mutation({
            query: (data) => ({
                url: API_ENDPOINTS.AUTH.PASSWORD_RESET_CONFIRM,
                method: "POST",
                data,
            }),
        }),

        sendEmailVerification: builder.mutation({
            query: () => ({
                url: API_ENDPOINTS.AUTH.EMAIL_VERIFICATION_SEND,
                method: "POST",
            }),
        }),

        confirmEmailVerification: builder.mutation({
            query: (data) => ({
                url: API_ENDPOINTS.AUTH.EMAIL_VERIFICATION_CONFIRM,
                method: "POST",
                data,
            }),
            invalidatesTags: ["Auth"],
        }),
    }),
});

export const {
    useConfirmEmailVerificationMutation,
    useForgotPasswordMutation,
    useGetProfileQuery,
    useLoginMutation,
    useLogoutMutation,
    useRefreshTokenMutation,
    useRegisterMutation,
    useResetPasswordMutation,
    useSendEmailVerificationMutation,
} = authApi;
