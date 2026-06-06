import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link } from "react-router-dom";

import { normalizeApiError } from "@/api/errorHandler";
import { useRegisterMutation } from "@/features/auth/api/authApi";
import InputField from "@/features/auth/components/InputField";
import { registerSchema } from "@/features/auth/schemas/authSchemas";

const RegisterPage = () => {
    const [formError, setFormError] = useState("");
    const [successMessage, setSuccessMessage] = useState("");
    const [registerUser, { isLoading }] = useRegisterMutation();

    const {
        register,
        handleSubmit,
        reset,
        formState: { errors },
    } = useForm({
        resolver: zodResolver(registerSchema),
        defaultValues: {
            first_name: "",
            last_name: "",
            email: "",
            password: "",
            password_confirm: "",
        },
    });

    const onSubmit = async (data) => {
        setFormError("");
        setSuccessMessage("");

        try {
            const payload = {
                email: data.email,
                first_name: data.first_name,
                last_name: data.last_name,
                password: data.password,
            };

            const response = await registerUser(payload).unwrap();

            reset();
            setSuccessMessage(
                response.email_verification_required
                    ? "Registration successful. Please check your email verification instructions."
                    : "Registration successful. You can now sign in."
            );
        } catch (error) {
            setFormError(normalizeApiError(error).message);
        }
    };

    return (
        <form onSubmit={handleSubmit(onSubmit)} noValidate>
            <div className="mb-6">
                <h2 className="text-2xl font-bold text-[#82ADD5]">
                    Create Account
                </h2>
                <p className="mt-2 text-sm text-gray-600">
                    Register for access to Environmental AMS workflows.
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

            <div className="grid gap-x-3 sm:grid-cols-2">
                <InputField
                    label="First name"
                    name="first_name"
                    autoComplete="given-name"
                    placeholder="First name"
                    register={register}
                    error={errors.first_name}
                    disabled={isLoading}
                />
                <InputField
                    label="Last name"
                    name="last_name"
                    autoComplete="family-name"
                    placeholder="Last name"
                    register={register}
                    error={errors.last_name}
                    disabled={isLoading}
                />
            </div>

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

            <InputField
                label="Password"
                name="password"
                type="password"
                autoComplete="new-password"
                placeholder="At least 8 characters"
                register={register}
                error={errors.password}
                disabled={isLoading}
            />

            <InputField
                label="Confirm password"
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
                {isLoading ? "Creating account..." : "Create Account"}
            </button>

            <p className="mt-6 text-center text-sm text-gray-600">
                Already registered?{" "}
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

export default RegisterPage;
