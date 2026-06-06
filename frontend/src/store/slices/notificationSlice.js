import { createSlice, nanoid } from "@reduxjs/toolkit";

const initialState = {
    items: [],
};

const notificationSlice = createSlice({
    name: "notifications",
    initialState,
    reducers: {
        addNotification: {
            reducer(state, action) {
                state.items.push(action.payload);
            },
            prepare({ type = "info", message, title = null, duration = 5000 }) {
                return {
                    payload: {
                        id: nanoid(),
                        type,
                        title,
                        message,
                        duration,
                        createdAt: new Date().toISOString(),
                    },
                };
            },
        },
        removeNotification(state, action) {
            state.items = state.items.filter((item) => item.id !== action.payload);
        },
        clearNotifications(state) {
            state.items = [];
        },
    },
});

export const { addNotification, clearNotifications, removeNotification } =
    notificationSlice.actions;

export const selectNotifications = (state) => state.notifications.items;
export const selectLatestNotification = (state) =>
    state.notifications.items[state.notifications.items.length - 1] ?? null;

export default notificationSlice.reducer;
