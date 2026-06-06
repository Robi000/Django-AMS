import apiClient from "@/api/authInterceptor";
import { CONTENT_TYPES } from "@/constants/apiConstants";

export const buildFormData = (payload = {}) => {
    const formData = new FormData();

    Object.entries(payload).forEach(([key, value]) => {
        if (value === undefined || value === null) {
            return;
        }

        if (Array.isArray(value)) {
            value.forEach((item) => formData.append(key, item));
            return;
        }

        formData.append(key, value);
    });

    return formData;
};

export const uploadFile = async ({
    url,
    file,
    fieldName = "file",
    data = {},
    onUploadProgress,
}) => {
    const formData = buildFormData({
        ...data,
        [fieldName]: file,
    });

    const response = await apiClient.post(url, formData, {
        headers: {
            "Content-Type": CONTENT_TYPES.MULTIPART,
        },
        onUploadProgress,
    });

    return response.data;
};

export const uploadFiles = async ({
    url,
    files,
    fieldName = "files",
    data = {},
    onUploadProgress,
}) => {
    const formData = buildFormData(data);

    files.forEach((file) => {
        formData.append(fieldName, file);
    });

    const response = await apiClient.post(url, formData, {
        headers: {
            "Content-Type": CONTENT_TYPES.MULTIPART,
        },
        onUploadProgress,
    });

    return response.data;
};
