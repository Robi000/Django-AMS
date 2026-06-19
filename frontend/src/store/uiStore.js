import { create } from "zustand";

export const useUiStore = create((set) => ({
    mobileSidebarOpen: false,
    sidebarCollapsed: false,

    closeMobileSidebar() {
        set({ mobileSidebarOpen: false });
    },

    openMobileSidebar() {
        set({ mobileSidebarOpen: true });
    },

    toggleMobileSidebar() {
        set((state) => ({ mobileSidebarOpen: !state.mobileSidebarOpen }));
    },

    toggleSidebarCollapsed() {
        set((state) => ({ sidebarCollapsed: !state.sidebarCollapsed }));
    },
}));

export default useUiStore;
