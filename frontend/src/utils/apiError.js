const DEFAULT_ERROR_MESSAGE = "Something went wrong. Please try again.";

const normalizePythonListMessage = (message) => {
    const trimmed = message.trim();
    const singleQuotedMatch = trimmed.match(/^\['(.+)'\]$/);
    const doubleQuotedMatch = trimmed.match(/^\["(.+)"\]$/);

    if (singleQuotedMatch?.[1]) {
        return singleQuotedMatch[1];
    }

    if (doubleQuotedMatch?.[1]) {
        return doubleQuotedMatch[1];
    }

    return trimmed;
};

export const cleanErrorMessage = (message) => {
    if (!message) {
        return "";
    }

    return normalizePythonListMessage(String(message))
        .replace(/\\"/g, '"')
        .replace(/\\'/g, "'")
        .trim();
};

const collectMessages = (value, parentKey = "") => {
    if (!value) {
        return [];
    }

    if (typeof value === "string") {
        return [cleanErrorMessage(value)];
    }

    if (Array.isArray(value)) {
        return value.flatMap((item) => collectMessages(item, parentKey));
    }

    if (typeof value === "object") {
        if (value.message) {
            return collectMessages(value.message, parentKey);
        }

        return Object.entries(value).flatMap(([key, nestedValue]) => {
            const messages = collectMessages(nestedValue, key);

            if (key === "non_field_errors" || key === "detail" || key === "message") {
                return messages;
            }

            return messages.map((message) =>
                parentKey ? `${parentKey}.${key}: ${message}` : `${key}: ${message}`
            );
        });
    }

    return [];
};

export const parseApiError = (error) => {
    if (error?.normalizedError) {
        return error.normalizedError;
    }

    if (!error?.response && error?.message && !error?.isAxiosError) {
        return {
            code: "client_error",
            message: cleanErrorMessage(error.message),
            status: null,
            details: null,
        };
    }

    if (error?.code === "ERR_NETWORK" || !error?.response) {
        return {
            code: "network_error",
            message: "Network error. Please check your connection and try again.",
            status: null,
            details: null,
        };
    }

    const data = error.response?.data ?? error.data ?? {};
    const status = error.response?.status ?? data.status_code ?? null;
    const code = data.error?.code ?? data.code ?? null;
    const directMessages = [
        data.error?.message,
        data.message,
        data.detail,
        data.error,
    ].flatMap((value) => collectMessages(value));
    const detailMessages = collectMessages(data.error?.details ?? data.details);
    const fallbackMessages = collectMessages(data);
    const message =
        [...directMessages, ...detailMessages, ...fallbackMessages].find(Boolean) ??
        DEFAULT_ERROR_MESSAGE;

    return {
        code,
        message,
        status,
        details: data.error?.details ?? data.details ?? data,
    };
};

export const attachNormalizedError = (error) => {
    error.normalizedError = parseApiError(error);
    return error;
};
