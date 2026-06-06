import { createSlice } from "@reduxjs/toolkit";

const initialState = {
    theme: "light",
    locale: "en",
    pageSize: 20,
    compactMode: false,
    reducedMotion: false,
};

const settingsSlice = createSlice({
    name: "settings",
    initialState,
    reducers: {
        setTheme(state, action) {
            state.theme = action.payload;
        },
        setLocale(state, action) {
            state.locale = action.payload;
        },
        setPageSize(state, action) {
            state.pageSize = action.payload;
        },
        setCompactMode(state, action) {
            state.compactMode = Boolean(action.payload);
        },
        setReducedMotion(state, action) {
            state.reducedMotion = Boolean(action.payload);
        },
        resetSettings() {
            return initialState;
        },
    },
});

export const {
    resetSettings,
    setCompactMode,
    setLocale,
    setPageSize,
    setReducedMotion,
    setTheme,
} = settingsSlice.actions;

export const selectSettings = (state) => state.settings;

export default settingsSlice.reducer;
