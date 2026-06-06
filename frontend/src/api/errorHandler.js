const getErrorMessage = (data, fallback) => {
    if (!data) {
        return fallback;
    }

    if (typeof data === "string") {
        return data;
    }

    return (
        data.message ??
        data.detail ??
        data.error ??
        data.non_field_errors?.[0] ??
        fallback
    );
};

export const normalizeApiError = (error) => {
    if (!error?.response && !error?.status) {
        return {
            status: 500,
            message: "Network error occurred.",
            errors: null,
            originalError: error,
        };
    }

    const response = error.response ?? error;
    const status = response?.status ?? error?.status ?? null;
    const data = response?.data ?? error?.data ?? null;

    return {
        status,
        message: getErrorMessage(data, "Unexpected server error."),
        errors: data?.errors ?? data ?? null,
        originalError: error,
    };
};

export const getRtkQueryErrorMessage = (error) =>
    normalizeApiError(error).message;
