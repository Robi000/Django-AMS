import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";

import FormField from "@/components/forms/FormField";
import SubmitButton from "@/components/forms/SubmitButton";
import { useLoginMutation } from "@/hooks/useAuthMutations";
import { parseApiError } from "@/utils/apiError";

const initialFormState = {
    email: "",
    password: "",
};

const validate = (form) => {
    const errors = {};

    if (!form.email.trim()) {
        errors.email = "Email is required.";
    }

    if (!form.password) {
        errors.password = "Password is required.";
    }

    return errors;
};

const LoginPage = () => {
    const [form, setForm] = useState(initialFormState);
    const [errors, setErrors] = useState({});
    const [formError, setFormError] = useState("");
    const loginMutation = useLoginMutation();
    const navigate = useNavigate();
    const location = useLocation();
    const fromPath = location.state?.from?.pathname;
    const nextPath = fromPath && fromPath !== "/" ? fromPath : "/dashboard";

    const handleChange = (event) => {
        const { name, value } = event.target;
        setForm((current) => ({ ...current, [name]: value }));
        setErrors((current) => ({ ...current, [name]: "" }));
        setFormError("");
    };

    const handleSubmit = async (event) => {
        event.preventDefault();

        const nextErrors = validate(form);
        setErrors(nextErrors);

        if (Object.keys(nextErrors).length > 0) {
            return;
        }

        try {
            await loginMutation.mutateAsync({
                email: form.email.trim(),
                password: form.password,
            });
            navigate(nextPath, { replace: true });
        } catch (error) {
            setFormError(parseApiError(error).message);
        }
    };

    return (
        <form className="auth-form" onSubmit={handleSubmit} noValidate>
            <div className="form-heading">
                <h2>Login</h2>
                <p>Sign in to continue to your association workspace.</p>
            </div>

            {formError ? <div className="form-alert">{formError}</div> : null}

            <FormField
                label="Email"
                name="email"
                type="email"
                autoComplete="email"
                placeholder="you@example.com"
                value={form.email}
                onChange={handleChange}
                error={errors.email}
                required
            />

            <FormField
                label="Password"
                name="password"
                type="password"
                autoComplete="current-password"
                placeholder="Enter your password"
                value={form.password}
                onChange={handleChange}
                error={errors.password}
                required
            />

            <div className="form-row align-end">
                <Link to="/forgot-password">Forgot password?</Link>
            </div>

            <SubmitButton
                isLoading={loginMutation.isPending}
                loadingText="Signing in..."
            >
                Login
            </SubmitButton>

            <p className="auth-switch">
                Need an account? <Link to="/register">Register</Link>
            </p>
        </form>
    );
};

export default LoginPage;
