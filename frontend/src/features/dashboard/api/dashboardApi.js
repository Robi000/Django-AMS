import { apiSlice } from "@/api/apiSlice";
import API_ENDPOINTS from "@/api/endpoints";

export const dashboardApi = apiSlice.injectEndpoints({
    endpoints: (builder) => ({
        getDashboardHealth: builder.query({
            query: () => ({
                url: API_ENDPOINTS.DASHBOARD.HEALTH,
                method: "GET",
            }),
            providesTags: ["Dashboard"],
        }),
    }),
});

export const { useGetDashboardHealthQuery } = dashboardApi;
