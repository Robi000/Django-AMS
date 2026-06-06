import { zodResolver } from "@hookform/resolvers/zod";
import { useMemo, useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useSearchParams } from "react-router-dom";

import { normalizeApiError } from "@/api/errorHandler";
import { useResetPasswordMutation } from "@/features/auth/api/authApi";
import InputField from "@/features/auth/components/InputField";
import { resetPasswordSchema } from "@/features/auth/schemas/authSchemas";

const ResetPasswordPage = () => {
    const [formError, setFormError] = useState("");
    const [successMessage, setSuccessMessage] = useState("");
    const [searchParams] = useSearchParams();
    const [resetPassword, { isLoading }] = useResetPasswordMutation();

    const defaultValues = useMemo(
        () => ({
            uid: searchParams.get("uid") ?? "",
            token: searchParams.get("token") ?? "",
            password: "",
            password_confirm: "",
        }),
        [searchParams]
    );

    const {
        register,
        handleSubmit,
        reset,
        formState: { errors },
    } = useForm({
        resolver: zodResolver(resetPasswordSchema),
        defaultValues,
    });

    const onSubmit = async (data) => {
        setFormError("");
        setSuccessMessage("");

        try {
            const payload = {
                uid: data.uid,
                token: data.token,
                password: data.password,
            };

            await resetPassword(payload).unwrap();
            reset({ ...defaultValues, password: "", password_confirm: "" });
            setSuccessMessage("Password reset successfully. You can now login.");
        } catch (error) {
            setFormError(normalizeApiError(error).message);
        }
    };

    return (
        <form onSubmit={handleSubmit(onSubmit)} noValidate>
            <div className="mb-6">
                <h2 className="text-2xl font-bold text-[#D5AB61]">
                    Choose New Password
                </h2>
                <p className="mt-2 text-sm text-gray-600">
                    Enter the reset credentials and your new password.
                </p>
            </div>

            {formError && (
                <div className="mb-4 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
                    {formError}
                </div>
            )}

            {successMessage && (
                <div className="mb-4 rounded-md border border-green-200 bg-green-50 px-3 py-2 text-sm text-green-700">
                    {successMessage}
                </div>
            )}

            <InputField
                label="Reset uid"
                name="uid"
                placeholder="uid"
                register={register}
                error={errors.uid}
                disabled={isLoading}
            />

            <InputField
                label="Reset token"
                name="token"
                placeholder="token"
                register={register}
                error={errors.token}
                disabled={isLoading}
            />

            <InputField
                label="New password"
                name="password"
                type="password"
                autoComplete="new-password"
                placeholder="At least 8 characters"
                register={register}
                error={errors.password}
                disabled={isLoading}
            />

            <InputField
                label="Confirm new password"
                name="password_confirm"
                type="password"
                autoComplete="new-password"
                placeholder="Repeat your password"
                register={register}
                error={errors.password_confirm}
                disabled={isLoading}
            />

            <button
                type="submit"
                disabled={isLoading}
                className="w-full rounded-md bg-[#D5AB61] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#c99d52] disabled:cursor-not-allowed disabled:opacity-70"
            >
                {isLoading ? "Resetting..." : "Reset Password"}
            </button>

            <p className="mt-6 text-center text-sm text-gray-600">
                Return to{" "}
                <Link
                    to="/login"
                    className="font-medium text-[#82ADD5] hover:underline"
                >
                    login
                </Link>
            </p>
        </form>
    );
};

export default ResetPasswordPage;
