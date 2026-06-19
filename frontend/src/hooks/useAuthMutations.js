import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useDispatch } from "react-redux";

import authService from "@/services/authService";
import { profilePortalApi } from "@/services/profilePortalApi";
import useAuthStore from "@/store/authStore";
import { parseApiError } from "@/utils/apiError";
import notify from "@/utils/toast";

export const useLoginMutation = () => {
    const setSession = useAuthStore((state) => state.setSession);
    const queryClient = useQueryClient();
    const dispatch = useDispatch();

    return useMutation({
        mutationFn: authService.login,
        onSuccess: (data) => {
            dispatch(profilePortalApi.util.resetApiState());
            setSession(data);
            queryClient.invalidateQueries({ queryKey: ["auth"] });
            notify.success("Logged in successfully.");
        },
        onError: (error) => {
            notify.error(parseApiError(error).message);
        },
    });
};

export const useRegisterMutation = () =>
    useMutation({
        mutationFn: authService.register,
        onSuccess: (data) => {
            const verificationMessage = data?.email_verification_required
                ? " Please check your email to verify your account."
                : "";

            notify.success(`Registration successful.${verificationMessage}`);
        },
        onError: (error) => {
            notify.error(parseApiError(error).message);
        },
    });

export const useForgotPasswordMutation = () =>
    useMutation({
        mutationFn: authService.requestPasswordReset,
        onSuccess: () => {
            notify.success("If the email exists, password reset instructions have been sent.");
        },
        onError: (error) => {
            notify.error(parseApiError(error).message);
        },
    });

export const useLogoutMutation = () => {
    const clearSession = useAuthStore((state) => state.clearSession);
    const queryClient = useQueryClient();
    const dispatch = useDispatch();

    return useMutation({
        mutationFn: authService.logout,
        onSettled: () => {
            clearSession();
            queryClient.clear();
            dispatch(profilePortalApi.util.resetApiState());
            notify.success("Logged out successfully.");
        },
    });
};
