import { combineReducers } from "@reduxjs/toolkit";

import { apiSlice } from "@/api/apiSlice";
import authReducer from "@/store/slices/authSlice";
import appReducer from "@/store/slices/appSlice";
import notificationReducer from "@/store/slices/notificationSlice";
import settingsReducer from "@/store/slices/settingsSlice";
import uiReducer from "@/store/slices/uiSlice";

const rootReducer = combineReducers({
    [apiSlice.reducerPath]: apiSlice.reducer,
    app: appReducer,
    auth: authReducer,
    notifications: notificationReducer,
    settings: settingsReducer,
    ui: uiReducer,
});

export default rootReducer;
