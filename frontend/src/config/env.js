const trimTrailingSlash = (value) => value?.replace(/\/+$/, "");

const env = {
    APP_NAME: import.meta.env.VITE_APP_NAME ?? "Association Management System",
    API_BASE_URL: trimTrailingSlash(
        import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000"
    ),
    APP_ENV: import.meta.env.VITE_APP_ENV ?? "development",
};

export default env;
