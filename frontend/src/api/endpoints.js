export const API_ENDPOINTS = {
    AUTH: {
        BASE: "/auth/",
        REGISTER: "/auth/register/",
        LOGIN: "/auth/login/",
        LOGOUT: "/auth/logout/",
        PROFILE: "/auth/profile/",
        REFRESH: "/auth/token/refresh/",
        TOKEN_REFRESH: "/auth/token/refresh/",
        TOKEN_VERIFY: "/auth/token/verify/",
        PASSWORD_RESET_REQUEST: "/auth/password-reset/request/",
        PASSWORD_RESET_CONFIRM: "/auth/password-reset/confirm/",
        EMAIL_VERIFICATION_SEND: "/auth/email-verification/send/",
        EMAIL_VERIFICATION_CONFIRM: "/auth/email-verification/confirm/",
    },
    MEMBERS: {
        LIST: "/members/",
        DETAIL: (id) => `/members/${id}/`,
    },
    APPROVALS: {
        LIST: "/approvals/",
        DETAIL: (id) => `/approvals/${id}/`,
    },
    PUBLICATIONS: {
        LIST: "/publications/",
        DETAIL: (id) => `/publications/${id}/`,
    },
    JOBS: {
        LIST: "/jobs/",
        DETAIL: (id) => `/jobs/${id}/`,
    },
    CERTIFICATES: {
        LIST: "/certificates/",
        DETAIL: (id) => `/certificates/${id}/`,
        VERIFY: (token) => `/certificates/verify/${token}/`,
    },
    DOCUMENTS: {
        LIST: "/documents/",
        DETAIL: (id) => `/documents/${id}/`,
        DOWNLOAD: (id) => `/documents/${id}/download/`,
    },
    FINANCE: {
        DASHBOARD: "/finance/dashboard/",
        INCOME: "/finance/income/",
        EXPENSES: "/finance/expenses/",
        REPORTS: "/finance/reports/",
    },
    REPORTS: {
        DASHBOARD: "/reports/dashboard/",
        EXPORTS: "/reports/exports/",
    },
    DASHBOARD: {
        HEALTH: "/dashboard/health/",
    },
};

export default API_ENDPOINTS;
