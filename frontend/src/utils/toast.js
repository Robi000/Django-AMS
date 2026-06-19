import { toast } from "react-toastify";

export const notify = {
    success(message) {
        toast.success(message);
    },
    error(message) {
        toast.error(message);
    },
    info(message) {
        toast.info(message);
    },
    sessionExpired() {
        toast.error("Your session expired. Please sign in again.", {
            toastId: "session-expired",
        });
    },
    refreshFailed() {
        toast.error("Could not refresh your session. Please sign in again.", {
            toastId: "refresh-failed",
        });
    },
};

export default notify;
