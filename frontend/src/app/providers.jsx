import { MutationCache, QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Provider as ReduxProvider } from "react-redux";
import { ToastContainer } from "react-toastify";
import "react-toastify/dist/ReactToastify.css";

import reduxStore from "@/store/reduxStore";

const queryClient = new QueryClient({
    defaultOptions: {
        queries: {
            retry: 1,
            staleTime: 1000 * 60 * 5,
            refetchOnWindowFocus: false,
        },
        mutations: {
            retry: false,
        },
    },
    mutationCache: new MutationCache(),
});

const AppProviders = ({ children }) => {
    return (
        <ReduxProvider store={reduxStore}>
            <QueryClientProvider client={queryClient}>
                {children}
                <ToastContainer
                    position="top-right"
                    autoClose={3500}
                    hideProgressBar={false}
                    newestOnTop
                    closeOnClick
                    pauseOnFocusLoss
                    draggable
                    pauseOnHover
                    theme="colored"
                />
            </QueryClientProvider>
        </ReduxProvider>
    );
};

export default AppProviders;
