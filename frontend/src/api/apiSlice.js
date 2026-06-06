import { createApi } from "@reduxjs/toolkit/query/react";

import { customBaseQuery } from "@/api/baseQuery";

export const apiSlice = createApi({
    reducerPath: "api",
    baseQuery: customBaseQuery(),
    tagTypes: [
        "Auth",
        "Accounts",
        "Members",
        "Approvals",
        "Publications",
        "Jobs",
        "Certificates",
        "Documents",
        "Finance",
        "Reports",
        "Dashboard",
        "Notifications",
        "Uploads",
        "Permissions",
        "Workflows",
    ],
    endpoints: () => ({}),
});

export default apiSlice;
