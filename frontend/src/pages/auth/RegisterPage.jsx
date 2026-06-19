import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import FormField from "@/components/forms/FormField";
import SubmitButton from "@/components/forms/SubmitButton";
import { useRegisterMutation } from "@/hooks/useAuthMutations";
import { parseApiError } from "@/utils/apiError";

const initialFormState = {
    first_name: "",
    last_name: "",
    email: "",
    password: "",
};

const validate = (form) => {
    const errors = {};

    if (!form.first_name.trim()) {
        errors.first_name = "First name is required.";
    }

    if (!form.last_name.trim()) {
        errors.last_name = "Last name is required.";
    }

    if (!form.email.trim()) {
        errors.email = "Email is required.";
    }

    if (!form.password) {
        errors.password = "Password is required.";
    } else if (form.password.length < 8) {
        errors.password = "Use at least 8 characters.";
    }

    return errors;
};

const RegisterPage = () => {
    const [form, setForm] = useState(initialFormState);
    const [errors, setErrors] = useState({});
    const [formError, setFormError] = useState("");
    const registerMutation = useRegisterMutation();
    const navigate = useNavigate();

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
            await registerMutation.mutateAsync({
                first_name: form.first_name.trim(),
                last_name: form.last_name.trim(),
                email: form.email.trim(),
                password: form.password,
            });
            navigate("/login", { replace: true });
        } catch (error) {
            setFormError(parseApiError(error).message);
        }
    };

    return (
        <form className="auth-form" onSubmit={handleSubmit} noValidate>
            <div className="form-heading">
                <h2>Register</h2>
                <p>Email verification may be required before full account access.</p>
            </div>

            {formError ? <div className="form-alert">{formError}</div> : null}

            <div className="field-grid">
                <FormField
                    label="First Name"
                    name="first_name"
                    autoComplete="given-name"
                    placeholder="John"
                    value={form.first_name}
                    onChange={handleChange}
                    error={errors.first_name}
                    required
                />
                <FormField
                    label="Last Name"
                    name="last_name"
                    autoComplete="family-name"
                    placeholder="Doe"
                    value={form.last_name}
                    onChange={handleChange}
                    error={errors.last_name}
                    required
                />
            </div>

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
                autoComplete="new-password"
                placeholder="Create a password"
                value={form.password}
                onChange={handleChange}
                error={errors.password}
                required
            />

            <SubmitButton
                isLoading={registerMutation.isPending}
                loadingText="Creating account..."
            >
                Register
            </SubmitButton>

            <p className="auth-switch">
                Already have an account? <Link to="/login">Login</Link>
            </p>
        </form>
    );
};

export default RegisterPage;
