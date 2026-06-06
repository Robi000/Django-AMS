import { Landmark } from "lucide-react";
import { Link, Outlet } from "react-router-dom";

const AuthLayout = () => {
    return (
        <main className="flex min-h-screen items-center justify-center bg-highlight px-4 py-8">
            <section className="w-full max-w-md rounded-md border border-gray-200 bg-white p-6 shadow-sm">
                <div className="mb-7 flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-md bg-governance text-white">
                        <Landmark size={20} aria-hidden="true" />
                    </div>
                    <div>
                        <Link
                            to="/login"
                            className="font-bold text-governance focus:outline-none focus:ring-2 focus:ring-accent/40"
                        >
                            Environmental AMS
                        </Link>
                        <p className="text-xs text-gray-500">Secure governance access</p>
                    </div>
                </div>

                <Outlet />
            </section>
        </main>
    );
};

export default AuthLayout;
