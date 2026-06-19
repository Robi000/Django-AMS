import { Outlet } from "react-router-dom";

const AuthLayout = () => {
    return (
        <main className="auth-page">
            <section className="auth-panel" aria-label="Authentication">
                <div className="auth-brand">
                    <span className="brand-mark">AMS</span>
                    <div>
                        <p>Association Management System</p>
                        <h1>Member Access</h1>
                    </div>
                </div>
                <Outlet />
            </section>
        </main>
    );
};

export default AuthLayout;
