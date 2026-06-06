import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link } from "react-router-dom";

import { normalizeApiError } from "@/api/errorHandler";
import { useForgotPasswordMutation } from "@/features/auth/api/authApi";
import InputField from "@/features/auth/components/InputField";
import { forgotPasswordSchema } from "@/features/auth/schemas/authSchemas";

const ForgotPasswordPage = () => {
    const [formError, setFormError] = useState("");
    const [responseDetails, setResponseDetails] = useState(null);
    const [forgotPassword, { isLoading }] = useForgotPasswordMutation();

    const {
        register,
        handleSubmit,
        formState: { errors },
    } = useForm({
        resolver: zodResolver(forgotPasswordSchema),
        defaultValues: {
            email: "",
        },
    });

    const onSubmit = async (data) => {
        setFormError("");
        setResponseDetails(null);

        try {
            const response = await forgotPassword(data).unwrap();

            setResponseDetails(response);
        } catch (error) {
            setFormError(normalizeApiError(error).message);
        }
    };

    return (
        <form onSubmit={handleSubmit(onSubmit)} noValidate>
            <div className="mb-6">
                <h2 className="text-2xl font-bold text-[#D5AB61]">
                    Reset Password
                </h2>
                <p className="mt-2 text-sm text-gray-600">
                    Enter your account email to request reset instructions.
                </p>
            </div>

            {formError && (
                <div className="mb-4 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
                    {formError}
                </div>
            )}

            {responseDetails && (
                <div className="mb-4 rounded-md border border-green-200 bg-green-50 px-3 py-2 text-sm text-green-700">
                    Password reset instructions were generated. Check your email
                    or development delivery response.
                </div>
            )}

            <InputField
                label="Email"
                name="email"
                type="email"
                autoComplete="email"
                placeholder="you@example.com"
                register={register}
                error={errors.email}
                disabled={isLoading}
            />

            <button
                type="submit"
                disabled={isLoading}
                className="w-full rounded-md bg-[#D5AB61] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#c99d52] disabled:cursor-not-allowed disabled:opacity-70"
            >
                {isLoading ? "Sending..." : "Send Reset Instructions"}
            </button>

            <p className="mt-6 text-center text-sm text-gray-600">
                Remembered your password?{" "}
                <Link
                    to="/login"
                    className="font-medium text-[#82ADD5] hover:underline"
                >
                    Login
                </Link>
            </p>
        </form>
    );
};

export default ForgotPasswordPage;
