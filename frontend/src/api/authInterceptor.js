import axios from "axios";

import apiClient from "@/api/axios";
import API_ENDPOINTS from "@/api/endpoints";
import { normalizeApiError } from "@/api/errorHandler";
import { retryRequest } from "@/api/retryHandler";
import { tokenService } from "@/api/tokenService";
import env from "@/config/env";
import {
    API_RETRY_FLAG,
    AUTH_HEADER_PREFIX,
    CONTENT_TYPES,
} from "@/constants/apiConstants";

let unauthorizedHandler = null;
let errorHandler = null;
let tokenRefreshHandler = null;
let isRefreshing = false;
let refreshSubscribers = [];
let interceptorsConfigured = false;

export const setApiUnauthorizedHandler = (handler) => {
    unauthorizedHandler = handler;
};

export const setApiErrorHandler = (handler) => {
    errorHandler = handler;
};

export const setApiTokenRefreshHandler = (handler) => {
    tokenRefreshHandler = handler;
};

const notifyRefreshSubscribers = (error, accessToken = null) => {
    refreshSubscribers.forEach(({ resolve, reject }) => {
        if (error) {
            reject(error);
            return;
        }

        resolve(accessToken);
    });
    refreshSubscribers = [];
};

const queueRefreshSubscriber = () =>
    new Promise((resolve, reject) => {
        refreshSubscribers.push({ resolve, reject });
    });

export const refreshAccessToken = async () => {
    const refresh = tokenService.getRefreshToken();

    if (!refresh) {
        throw new Error("No refresh token.");
    }

    const response = await axios.post(
        `${env.API_BASE_URL}${API_ENDPOINTS.AUTH.REFRESH}`,
        { refresh },
        {
            headers: {
                "Content-Type": CONTENT_TYPES.JSON,
            },
        }
    );

    const access = response.data?.access;
    const nextRefresh = response.data?.refresh ?? refresh;

    if (!access) {
        throw new Error("Refresh response did not include an access token.");
    }

    tokenService.setTokens({ access, refresh: nextRefresh });
    tokenRefreshHandler?.({ accessToken: access, refreshToken: nextRefresh });

    return access;
};

export const setupAuthInterceptors = (client) => {
    if (interceptorsConfigured) {
        return client;
    }

    interceptorsConfigured = true;

    client.interceptors.request.use(
        (config) => {
            const token = tokenService.getAccessToken();

            if (token) {
                config.headers.Authorization = `${AUTH_HEADER_PREFIX} ${token}`;
            }

            return config;
        },
        (error) => Promise.reject(error)
    );

    client.interceptors.response.use(
        (response) => response,
        async (error) => {
            const originalRequest = error.config;
            const status = error.response?.status;

            if (status === 401 && originalRequest?.[API_RETRY_FLAG]) {
                tokenService.clearTokens();
                unauthorizedHandler?.(normalizeApiError(error));

                return Promise.reject(error);
            }

            if (status === 401 && originalRequest && !originalRequest[API_RETRY_FLAG]) {
                originalRequest[API_RETRY_FLAG] = true;
                originalRequest.headers = originalRequest.headers ?? {};

                if (isRefreshing) {
                    const access = await queueRefreshSubscriber();

                    originalRequest.headers.Authorization = `${AUTH_HEADER_PREFIX} ${access}`;
                    return client(originalRequest);
                }

                isRefreshing = true;

                try {
                    const access = await refreshAccessToken();

                    notifyRefreshSubscribers(null, access);
                    originalRequest.headers.Authorization = `${AUTH_HEADER_PREFIX} ${access}`;

                    return client(originalRequest);
                } catch (refreshError) {
                    notifyRefreshSubscribers(refreshError);
                    tokenService.clearTokens();
                    unauthorizedHandler?.(normalizeApiError(refreshError));

                    return Promise.reject(refreshError);
                } finally {
                    isRefreshing = false;
                }
            }

            const normalizedError = normalizeApiError(error);
            errorHandler?.(normalizedError);

            return Promise.reject(error);
        }
    );

    return client;
};

setupAuthInterceptors(apiClient);

export const requestWithRetry = (request) => retryRequest(request);

export default apiClient;
