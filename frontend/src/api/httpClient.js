import axios from "axios";

import API_ENDPOINTS from "@/constants/apiEndpoints";
import { AUTH_EVENTS } from "@/constants/authConstants";
import env from "@/config/env";
import { getAuthState } from "@/store/authStore";
import { attachNormalizedError } from "@/utils/apiError";

const REQUEST_TIMEOUT_MS = 30000;

export const publicApiClient = axios.create({
    baseURL: env.API_BASE_URL,
    timeout: REQUEST_TIMEOUT_MS,
    headers: {
        "Content-Type": "application/json",
    },
});

export const apiClient = axios.create({
    baseURL: env.API_BASE_URL,
    timeout: REQUEST_TIMEOUT_MS,
    headers: {
        "Content-Type": "application/json",
    },
});

let refreshPromise = null;

const isRefreshEndpoint = (url = "") =>
    url.includes(API_ENDPOINTS.AUTH.TOKEN_REFRESH);

const dispatchAuthEvent = (eventName) => {
    if (typeof window !== "undefined") {
        window.dispatchEvent(new CustomEvent(eventName));
    }
};

export const refreshAccessToken = async () => {
    if (refreshPromise) {
        return refreshPromise;
    }

    refreshPromise = (async () => {
        const { refreshToken, setTokens, clearSession } = getAuthState();

        if (!refreshToken) {
            clearSession();
            throw new Error("No refresh token is available.");
        }

        try {
            const response = await publicApiClient.post(
                API_ENDPOINTS.AUTH.TOKEN_REFRESH,
                { refresh: refreshToken }
            );

            setTokens(response.data);

            return response.data.access;
        } catch (error) {
            clearSession();
            throw attachNormalizedError(error);
        } finally {
            refreshPromise = null;
        }
    })();

    return refreshPromise;
};

publicApiClient.interceptors.response.use(
    (response) => response,
    (error) => Promise.reject(attachNormalizedError(error))
);

apiClient.interceptors.request.use((config) => {
    const { accessToken } = getAuthState();

    if (accessToken) {
        config.headers.Authorization = `Bearer ${accessToken}`;
    }

    if (config.data instanceof FormData) {
        delete config.headers["Content-Type"];
        delete config.headers["content-type"];
    }

    return config;
});

apiClient.interceptors.response.use(
    (response) => response,
    async (error) => {
        const originalRequest = error.config ?? {};
        const status = error.response?.status;

        if (
            status !== 401 ||
            originalRequest._retry ||
            originalRequest.skipAuthRefresh ||
            isRefreshEndpoint(originalRequest.url)
        ) {
            return Promise.reject(attachNormalizedError(error));
        }

        originalRequest._retry = true;

        try {
            const accessToken = await refreshAccessToken();
            originalRequest.headers = originalRequest.headers ?? {};
            originalRequest.headers.Authorization = `Bearer ${accessToken}`;

            return apiClient(originalRequest);
        } catch (refreshError) {
            getAuthState().clearSession();
            dispatchAuthEvent(AUTH_EVENTS.REFRESH_FAILED);

            return Promise.reject(attachNormalizedError(refreshError));
        }
    }
);

export default apiClient;
