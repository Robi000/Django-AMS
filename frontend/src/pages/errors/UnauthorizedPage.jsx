import { Link } from "react-router-dom";

const UnauthorizedPage = () => {
    return (
        <main className="flex min-h-screen items-center justify-center bg-[#FFF2CC] px-4">
            <section className="w-full max-w-md rounded-xl bg-white p-8 text-center shadow">
                <p className="text-sm font-semibold text-[#82ADD5]">401</p>
                <h1 className="mt-2 text-2xl font-bold text-gray-900">
                    Login Required
                </h1>
                <p className="mt-3 text-sm leading-6 text-gray-600">
                    Please login to access this protected AMS workspace.
                </p>
                <Link
                    to="/login"
                    className="mt-6 inline-flex rounded-md bg-[#D5AB61] px-4 py-2 text-sm font-semibold text-white"
                >
                    Go to Login
                </Link>
            </section>
        </main>
    );
};

export default UnauthorizedPage;
