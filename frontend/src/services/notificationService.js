import toast from "react-hot-toast";

const notificationService = {
    success(message) {
        toast.success(message);
    },
    error(message) {
        toast.error(message);
    },
    info(message) {
        toast(message);
    },
};

export default notificationService;
