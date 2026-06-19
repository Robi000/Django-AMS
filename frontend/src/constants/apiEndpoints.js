export const API_ENDPOINTS = {
    AUTH: {
        LOGIN: "/api/v1/auth/login/",
        REGISTER: "/api/v1/auth/register/",
        PROFILE: "/api/v1/auth/profile/",
        PASSWORD_RESET_REQUEST: "/api/v1/auth/password-reset/request/",
        TOKEN_REFRESH: "/api/v1/auth/token/refresh/",
        TOKEN_VERIFY: "/api/v1/auth/token/verify/",
        LOGOUT: "/api/v1/auth/logout/",
    },
    MEMBERS: {
        LIST: "/api/v1/members/",
        DOCUMENTS: "/api/v1/members/documents/",
    },
};

export default API_ENDPOINTS;
