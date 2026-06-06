export const API_TIMEOUT = 30000;
export const REQUEST_TIMEOUT_MS = API_TIMEOUT;

export const REQUEST_RETRY_COUNT = 2;

export const PAGINATION_DEFAULT_PAGE = 1;
export const PAGINATION_DEFAULT_PAGE_SIZE = 10;
export const DEFAULT_PAGE_SIZE = PAGINATION_DEFAULT_PAGE_SIZE;

export const API_STATUS = {
    SUCCESS: "success",
    ERROR: "error",
};

export const TOKEN_KEYS = {
    ACCESS: "access_token",
    REFRESH: "refresh_token",
};

export const CONTENT_TYPES = {
    JSON: "application/json",
    MULTIPART: "multipart/form-data",
};

export const AUTH_STORAGE_KEY = "environmental_ams.auth";
export const AUTH_HEADER_PREFIX = "Bearer";
export const API_RETRY_FLAG = "_retry";
