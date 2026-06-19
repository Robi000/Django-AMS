export const AUTH_STORAGE_KEY = "ams.auth.session";

export const LEGACY_AUTH_STORAGE_KEYS = [
    "environmental_ams.auth",
    "access_token",
    "refresh_token",
    "auth",
];

export const AUTH_EVENTS = {
    SESSION_EXPIRED: "ams:auth-session-expired",
    REFRESH_FAILED: "ams:auth-refresh-failed",
};

export const AUTH_QUERY_KEYS = {
    SESSION: ["auth", "session"],
};
