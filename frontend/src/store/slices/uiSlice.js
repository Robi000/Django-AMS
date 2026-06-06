import { createSlice } from "@reduxjs/toolkit";

const initialState = {
    sidebarOpen: true,
    mobileMenuOpen: false,
    globalLoading: false,
    activeModal: null,
    modalProps: {},
};

const uiSlice = createSlice({
    name: "ui",
    initialState,
    reducers: {
        openSidebar(state) {
            state.sidebarOpen = true;
        },
        closeSidebar(state) {
            state.sidebarOpen = false;
        },
        toggleSidebar(state) {
            state.sidebarOpen = !state.sidebarOpen;
        },
        openMobileMenu(state) {
            state.mobileMenuOpen = true;
        },
        closeMobileMenu(state) {
            state.mobileMenuOpen = false;
        },
        setGlobalLoading(state, action) {
            state.globalLoading = Boolean(action.payload);
        },
        openModal(state, action) {
            state.activeModal = action.payload?.name ?? null;
            state.modalProps = action.payload?.props ?? {};
        },
        closeModal(state) {
            state.activeModal = null;
            state.modalProps = {};
        },
        resetUiState() {
            return initialState;
        },
    },
});

export const {
    closeMobileMenu,
    closeModal,
    closeSidebar,
    openMobileMenu,
    openModal,
    openSidebar,
    resetUiState,
    setGlobalLoading,
    toggleSidebar,
} = uiSlice.actions;

export const selectUi = (state) => state.ui;
export const selectGlobalLoading = (state) => state.ui.globalLoading;
export const selectActiveModal = (state) => state.ui.activeModal;

export default uiSlice.reducer;
