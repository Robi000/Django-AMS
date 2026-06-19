import { Navigate } from "react-router-dom";

import useMembershipAccess from "@/hooks/useMembershipAccess";

const MembershipIndexRedirect = () => {
    const membershipAccess = useMembershipAccess();

    if (membershipAccess.isLoading) {
        return (
            <section className="dashboard-page">
                <div className="page-panel">
                    <p>Loading membership access...</p>
                </div>
            </section>
        );
    }

    if (membershipAccess.shouldShowApplicationList) {
        return <Navigate to="/dashboard/membership/applications" replace />;
    }

    if (membershipAccess.canApply) {
        return <Navigate to="/dashboard/membership/apply" replace />;
    }

    return <Navigate to="/dashboard/membership/status" replace />;
};

export default MembershipIndexRedirect;
