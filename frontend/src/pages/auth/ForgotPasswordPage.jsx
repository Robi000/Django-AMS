import { useState } from "react";
import { Link } from "react-router-dom";

import FormField from "@/components/forms/FormField";
import SubmitButton from "@/components/forms/SubmitButton";
import { useForgotPasswordMutation } from "@/hooks/useAuthMutations";
import { parseApiError } from "@/utils/apiError";

const ForgotPasswordPage = () => {
    const [email, setEmail] = useState("");
    const [error, setError] = useState("");
    const [formError, setFormError] = useState("");
    const [hasSubmitted, setHasSubmitted] = useState(false);
    const forgotPasswordMutation = useForgotPasswordMutation();

    const handleSubmit = async (event) => {
        event.preventDefault();
        setError("");
        setFormError("");

        if (!email.trim()) {
            setError("Email is required.");
            return;
        }

        try {
            await forgotPasswordMutation.mutateAsync({ email: email.trim() });
            setHasSubmitted(true);
        } catch (apiError) {
            setFormError(parseApiError(apiError).message);
        }
    };

    return (
        <form className="auth-form" onSubmit={handleSubmit} noValidate>
            <div className="form-heading">
                <h2>Forgot Password</h2>
                <p>Request password reset instructions for your account email.</p>
            </div>

            {formError ? <div className="form-alert">{formError}</div> : null}

            {hasSubmitted ? (
                <div className="form-success">
                    If the email exists, password reset instructions have been sent.
                </div>
            ) : null}

            <FormField
                label="Email"
                name="email"
                type="email"
                autoComplete="email"
                placeholder="you@example.com"
                value={email}
                onChange={(event) => {
                    setEmail(event.target.value);
                    setError("");
                    setFormError("");
                }}
                error={error}
                required
            />

            <SubmitButton
                isLoading={forgotPasswordMutation.isPending}
                loadingText="Sending request..."
            >
                Send Reset Instructions
            </SubmitButton>

            <p className="auth-switch">
                Remembered your password? <Link to="/login">Login</Link>
            </p>
        </form>
    );
};

export default ForgotPasswordPage;
