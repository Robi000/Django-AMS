import { useEffect } from "react";
import { Provider } from "react-redux";
import { useDispatch, useSelector } from "react-redux";
import { Toaster } from "react-hot-toast";

import {
    setApiErrorHandler,
    setApiTokenRefreshHandler,
    setApiUnauthorizedHandler,
} from "@/api/authInterceptor";
import notificationService from "@/services/notificationService";
import { store } from "@/store";
import { logout, setCredentials } from "@/store/slices/authSlice";
import {
    addNotification,
    selectLatestNotification,
} from "@/store/slices/notificationSlice";

const StoreEventBridge = ({ children }) => {
    const dispatch = useDispatch();

    useEffect(() => {
        setApiUnauthorizedHandler(() => {
            dispatch(logout({ reason: "session_expired" }));
            dispatch(
                addNotification({
                    type: "error",
                    message: "Your session expired. Please sign in again.",
                })
            );
        });

        setApiErrorHandler((error) => {
            dispatch(
                addNotification({
                    type: "error",
                    message: error.message,
                })
            );
        });

        setApiTokenRefreshHandler((tokens) => {
            dispatch(setCredentials(tokens));
        });

        return () => {
            setApiUnauthorizedHandler(null);
            setApiErrorHandler(null);
            setApiTokenRefreshHandler(null);
        };
    }, [dispatch]);

    return children;
};

const NotificationBridge = () => {
    const latestNotification = useSelector(selectLatestNotification);

    useEffect(() => {
        if (!latestNotification?.message) {
            return;
        }

        const notify =
            notificationService[latestNotification.type] ??
            notificationService.info;

        notify(latestNotification.message);
    }, [latestNotification]);

    return null;
};

const AppProviders = ({ children }) => {
    return (
        <Provider store={store}>
            <StoreEventBridge>
                {children}
                <NotificationBridge />
            </StoreEventBridge>
            <Toaster position="top-right" />
        </Provider>
    );
};

export default AppProviders;
