import { REQUEST_RETRY_COUNT } from "@/constants/apiConstants";

export const shouldRetryRequest = (error) => {
    if (!error?.response && !error?.status) {
        return true;
    }

    const status = error.response?.status ?? error.status;

    return status >= 500;
};

export const waitForRetry = (attempt) =>
    new Promise((resolve) => {
        globalThis.setTimeout(resolve, Math.min(1000 * 2 ** attempt, 5000));
    });

export const retryRequest = async (request, retryCount = REQUEST_RETRY_COUNT) => {
    let lastError = null;

    for (let attempt = 0; attempt <= retryCount; attempt += 1) {
        try {
            return await request();
        } catch (error) {
            lastError = error;

            if (attempt >= retryCount || !shouldRetryRequest(error)) {
                throw error;
            }

            await waitForRetry(attempt);
        }
    }

    throw lastError;
};
