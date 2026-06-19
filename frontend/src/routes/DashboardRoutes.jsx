import { lazy } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

import ComingSoonPage from "@/components/dashboard/ComingSoonPage";
import DashboardLayout from "@/layouts/DashboardLayout";

const CertificatesPage = lazy(() => import("@/pages/dashboard/CertificatesPage"));
const DashboardHome = lazy(() => import("@/pages/dashboard/DashboardHome"));
const DocumentsPage = lazy(() => import("@/pages/dashboard/DocumentsPage"));
const FinancePage = lazy(() => import("@/pages/dashboard/FinancePage"));
const JobsPage = lazy(() => import("@/pages/dashboard/JobsPage"));
const ApplyMembershipPage = lazy(() =>
    import("@/pages/membership/ApplyMembershipPage")
);
const MembershipComingSoonPage = lazy(() =>
    import("@/pages/membership/MembershipComingSoonPage")
);
const MembershipIndexRedirect = lazy(() =>
    import("@/pages/membership/MembershipIndexRedirect")
);
const MembershipStatusPage = lazy(() =>
    import("@/pages/membership/MembershipStatusPage")
);
const MembershipApplicationsPage = lazy(() =>
    import("@/pages/membership-applications/MembershipApplicationsPage")
);
const AdmissionVotingPage = lazy(() =>
    import("@/pages/membership-admission-voting/AdmissionVotingPage")
);
const PublicationsPage = lazy(() => import("@/pages/dashboard/PublicationsPage"));

const DashboardRoutes = () => {
    return (
        <Routes>
            <Route element={<DashboardLayout />}>
                <Route index element={<DashboardHome />} />
                <Route path="membership" element={<MembershipIndexRedirect />} />
                <Route path="membership/apply" element={<ApplyMembershipPage />} />
                <Route
                    path="membership/applications"
                    element={<MembershipApplicationsPage />}
                />
                <Route
                    path="membership/admission-voting"
                    element={<AdmissionVotingPage />}
                />
                <Route path="membership/status" element={<MembershipStatusPage />} />
                <Route
                    path="membership/directory"
                    element={
                        <MembershipComingSoonPage
                            title="Member Directory"
                            description="Member directory features are coming soon."
                        />
                    }
                />
                <Route
                    path="membership/renewals"
                    element={
                        <MembershipComingSoonPage
                            title="Renewals"
                            description="Membership renewal features are coming soon."
                        />
                    }
                />
                <Route
                    path="membership/documents"
                    element={
                        <MembershipComingSoonPage
                            title="Documents"
                            description="Full membership document management is coming soon."
                        />
                    }
                />
                <Route path="publications" element={<PublicationsPage />} />
                <Route path="approvals" element={<AdmissionVotingPage />} />
                <Route path="jobs" element={<JobsPage />} />
                <Route path="certificates" element={<CertificatesPage />} />
                <Route path="finance" element={<FinancePage />} />
                <Route path="documents" element={<DocumentsPage />} />
                <Route
                    path="reports"
                    element={
                        <ComingSoonPage
                            title="Reports"
                            description="Governance reporting screens are being prepared."
                        />
                    }
                />
                <Route
                    path="settings"
                    element={
                        <ComingSoonPage
                            title="Settings"
                            description="System settings will be available here."
                        />
                    }
                />
                <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Route>
        </Routes>
    );
};

export default DashboardRoutes;
