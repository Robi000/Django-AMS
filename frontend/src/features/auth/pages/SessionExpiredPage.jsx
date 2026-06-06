import { Link } from "react-router-dom";

const SessionExpiredPage = () => {
    return (
        <div>
            <div className="mb-6 rounded-lg bg-[#FFF2CC] px-4 py-5 text-center">
                <h2 className="text-2xl font-bold text-[#D5AB61]">
                    Session Expired
                </h2>
                <p className="mt-2 text-sm leading-6 text-gray-700">
                    Your secure session has ended. Please login again to
                    continue using Environmental AMS.
                </p>
            </div>

            <Link
                to="/login"
                className="block w-full rounded-md bg-[#D5AB61] px-4 py-2.5 text-center text-sm font-semibold text-white transition hover:bg-[#c99d52]"
            >
                Login Again
            </Link>
        </div>
    );
};

export default SessionExpiredPage;
