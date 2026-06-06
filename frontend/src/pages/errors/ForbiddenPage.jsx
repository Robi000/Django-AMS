import { Link } from "react-router-dom";

const ForbiddenPage = () => {
    return (
        <main className="flex min-h-screen items-center justify-center bg-gray-100 px-4">
            <section className="w-full max-w-md rounded-xl bg-white p-8 text-center shadow">
                <p className="text-sm font-semibold text-[#82ADD5]">403</p>
                <h1 className="mt-2 text-2xl font-bold text-gray-900">
                    Access Restricted
                </h1>
                <p className="mt-3 text-sm leading-6 text-gray-600">
                    This governance area is restricted by role or committee
                    assignment.
                </p>
                <Link
                    to="/"
                    className="mt-6 inline-flex rounded-md bg-[#D5AB61] px-4 py-2 text-sm font-semibold text-white"
                >
                    Return Home
                </Link>
            </section>
        </main>
    );
};

export default ForbiddenPage;
