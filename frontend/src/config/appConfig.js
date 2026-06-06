import env from "@/config/env";

export const appConfig = {
    name: env.APP_NAME || "Environmental AMS",
    environment: env.APP_ENV || "development",
    apiBaseUrl: env.API_BASE_URL,
};

export default appConfig;
