import { useCallback, useEffect, useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";

import MembershipApplicationForm from "@/components/membership-applications/MembershipApplicationForm";
import useMembershipAccess from "@/hooks/useMembershipAccess";
import membershipApplicationService from "@/services/membershipApplicationService";
import { parseApiError } from "@/utils/apiError";
import notify from "@/utils/toast";
import "@/pages/membership-applications/MembershipApplicationsPage.css";

const ApplyMembershipPage = () => {
    const navigate = useNavigate();
    const queryClient = useQueryClient();
    const membershipAccess = useMembershipAccess();
    const [membershipTypes, setMembershipTypes] = useState([]);
    const [typesLoading, setTypesLoading] = useState(false);
    const [typesError, setTypesError] = useState("");
    const [submitting, setSubmitting] = useState(false);

    const fetchMembershipTypes = useCallback(async () => {
        setTypesLoading(true);
        setTypesError("");

        try {
            const data = await membershipApplicationService.getMembershipTypes();
            setMembershipTypes(data.results);
        } catch (error) {
            const message = parseApiError(error).message;
            setTypesError(message);
            notify.error(message);
        } finally {
            setTypesLoading(false);
        }
    }, []);

    useEffect(() => {
        if (membershipAccess.canApply) {
            fetchMembershipTypes();
        }
    }, [fetchMembershipTypes, membershipAccess.canApply]);

    if (membershipAccess.isLoading) {
        return (
            <section className="mem-app-card">
                <p className="mem-app-muted">Loading membership access...</p>
            </section>
        );
    }

    if (!membershipAccess.canApply) {
        if (membershipAccess.shouldShowApplicationList) {
            return <Navigate to="/dashboard/membership/applications" replace />;
        }

        return <Navigate to="/dashboard/membership/status" replace />;
    }

    const handleCreateApplication = async (payload) => {
        setSubmitting(true);

        try {
            await membershipApplicationService.createApplication(payload);
            notify.success("Membership application submitted successfully.");
            await queryClient.invalidateQueries({ queryKey: ["membership", "access"] });
            navigate("/dashboard/membership/status", { replace: true });
        } catch (error) {
            const message = parseApiError(error).message;
            notify.error(message);
            throw error;
        } finally {
            setSubmitting(false);
        }
    };

    return (
        <div className="mem-app-page">
            <header className="mem-app-header">
                <p className="mem-app-kicker">Membership application</p>
                <h1>Apply for Membership</h1>
                <p>
                    Submit one membership application. The backend assigns the
                    applicant from your signed-in account.
                </p>
            </header>

            <MembershipApplicationForm
                disabled={membershipAccess.isFetching}
                membershipTypes={membershipTypes}
                onCreate={handleCreateApplication}
                submitting={submitting}
                typesError={typesError}
                typesLoading={typesLoading}
            />

            <section className="mem-app-card">
                <div className="mem-app-section-heading">
                    <h2>Supporting Documents</h2>
                    <p>
                        After your application is created, you will be taken to your
                        application status page where supporting documents can be
                        uploaded for that application.
                    </p>
                </div>
            </section>
        </div>
    );
};

export default ApplyMembershipPage;
