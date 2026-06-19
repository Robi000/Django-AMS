import { configureStore } from "@reduxjs/toolkit";

import { profilePortalApi } from "@/services/profilePortalApi";

export const reduxStore = configureStore({
    reducer: {
        [profilePortalApi.reducerPath]: profilePortalApi.reducer,
    },
    middleware: (getDefaultMiddleware) =>
        getDefaultMiddleware().concat(profilePortalApi.middleware),
});

export default reduxStore;
