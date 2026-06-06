import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useLocation, useNavigate } from "react-router-dom";

import { normalizeApiError } from "@/api/errorHandler";
import InputField from "@/features/auth/components/InputField";
import { useLoginMutation } from "@/features/auth/api/authApi";
import { useAuth } from "@/features/auth/hooks/useAuth";
import { loginSchema } from "@/features/auth/schemas/authSchemas";

const LoginPage = () => {
    const [formError, setFormError] = useState("");
    const [login, { isLoading }] = useLoginMutation();
    const { persistSession } = useAuth();
    const navigate = useNavigate();
    const location = useLocation();
    const nextPath = location.state?.from?.pathname ?? "/";

    const {
        register,
        handleSubmit,
        formState: { errors },
    } = useForm({
        resolver: zodResolver(loginSchema),
        defaultValues: {
            email: "",
            password: "",
        },
    });

    const onSubmit = async (data) => {
        setFormError("");

        try {
            const response = await login(data).unwrap();

            persistSession(response);
            navigate(nextPath, { replace: true });
        } catch (error) {
            setFormError(normalizeApiError(error).message);
        }
    };

    return (
        <form onSubmit={handleSubmit(onSubmit)} noValidate>
            <div className="mb-6">
                <h2 className="text-2xl font-bold text-[#D5AB61]">Login</h2>
                <p className="mt-2 text-sm text-gray-600">
                    Sign in to continue to the Environmental AMS portal.
                </p>
            </div>

            {formError && (
                <div className="mb-4 rounded-md border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
                    {formError}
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

            <InputField
                label="Password"
                name="password"
                type="password"
                autoComplete="current-password"
                placeholder="Enter your password"
                register={register}
                error={errors.password}
                disabled={isLoading}
            />

            <div className="mb-5 flex justify-end">
                <Link
                    to="/forgot-password"
                    className="text-sm font-medium text-[#82ADD5] hover:underline"
                >
                    Forgot password?
                </Link>
            </div>

            <button
                type="submit"
                disabled={isLoading}
                className="w-full rounded-md bg-[#D5AB61] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-[#c99d52] disabled:cursor-not-allowed disabled:opacity-70"
            >
                {isLoading ? "Signing in..." : "Login"}
            </button>

            <p className="mt-6 text-center text-sm text-gray-600">
                Need an account?{" "}
                <Link
                    to="/register"
                    className="font-medium text-[#82ADD5] hover:underline"
                >
                    Register
                </Link>
            </p>
        </form>
    );
};

export default LoginPage;
