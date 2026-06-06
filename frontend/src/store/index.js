import { configureStore } from "@reduxjs/toolkit";

import { apiSlice } from "@/api/apiSlice";
import { authPersistenceListener } from "@/store/listeners/authPersistenceListener";
import {
    authSessionListener,
    scheduleAutoLogout,
} from "@/store/listeners/authSessionListener";

import rootReducer from "./rootReducer";

export const store = configureStore({
    reducer: rootReducer,
    devTools: import.meta.env.DEV,
    middleware: (getDefaultMiddleware) =>
        getDefaultMiddleware().concat(
            authPersistenceListener.middleware,
            authSessionListener.middleware,
            apiSlice.middleware
        ),
});

scheduleAutoLogout(store.dispatch, store.getState().auth.accessToken);

export default store;
