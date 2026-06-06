import axios from "axios";

import env from "@/config/env";
import { API_TIMEOUT, CONTENT_TYPES } from "@/constants/apiConstants";

const apiClient = axios.create({
    baseURL: env.API_BASE_URL,
    timeout: API_TIMEOUT,
    headers: {
        "Content-Type": CONTENT_TYPES.JSON,
    },
});

export default apiClient;
