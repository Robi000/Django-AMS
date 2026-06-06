import axios from "axios";

import API_ENDPOINTS from "@/api/endpoints";
import { normalizeApiError } from "@/api/errorHandler";
import { retryRequest } from "@/api/retryHandler";
import { tokenService } from "@/api/tokenService";
import env from "@/config/env";
import { AUTH_HEADER_PREFIX } from "@/constants/apiConstants";
import { logout, setCredentials } from "@/store/slices/authSlice";
import { addNotification } from "@/store/slices/notificationSlice";

const formatRtkError = (error) => {
    const normalizedError = normalizeApiError(error);

    return {
        status: normalizedError.status,
        data: {
            message: normalizedError.message,
            errors: normalizedError.errors,
        },
    };
};

export const refreshAccessToken = async () => {
    const refresh = tokenService.getRefreshToken();

    if (!refresh) {
        throw new Error("No refresh token.");
    }

    const response = await axios.post(
        `${env.API_BASE_URL}${API_ENDPOINTS.AUTH.REFRESH}`,
        { refresh }
    );

    const access = response.data?.access;
    const nextRefresh = response.data?.refresh ?? refresh;

    if (!access) {
        throw new Error("Refresh response did not include an access token.");
    }

    tokenService.setTokens({
        access,
        refresh: nextRefresh,
    });

    return {
        access,
        refresh: nextRefresh,
    };
};

const buildRequestConfig = ({ url, method = "GET", data, body, params, headers }) => {
    const token = tokenService.getAccessToken();

    return {
        url: `${env.API_BASE_URL}${url}`,
        method,
        data: body ?? data,
        params,
        headers: {
            Authorization: token ? `${AUTH_HEADER_PREFIX} ${token}` : "",
            ...headers,
        },
    };
};

export const customBaseQuery =
    () =>
    async (requestArgs, api) => {
        try {
            const response = await retryRequest(() =>
                axios(buildRequestConfig(requestArgs))
            );

            return {
                data: response.data,
            };
        } catch (error) {
            if (error.response?.status === 401) {
                try {
                    const tokens = await refreshAccessToken();

                    api.dispatch(
                        setCredentials({
                            accessToken: tokens.access,
                            refreshToken: tokens.refresh,
                            user: api.getState().auth?.user ?? null,
                        })
                    );

                    const response = await axios(
                        buildRequestConfig({
                            ...requestArgs,
                            headers: {
                                ...requestArgs.headers,
                                Authorization: `${AUTH_HEADER_PREFIX} ${tokens.access}`,
                            },
                        })
                    );

                    return {
                        data: response.data,
                    };
                } catch (refreshError) {
                    tokenService.clearTokens();
                    api.dispatch(logout({ reason: "session_expired" }));

                    return {
                        error: formatRtkError(refreshError),
                    };
                }
            }

            const normalizedError = normalizeApiError(error);

            api.dispatch(
                addNotification({
                    type: "error",
                    message: normalizedError.message,
                })
            );

            return {
                error: formatRtkError(error),
            };
        }
    };
