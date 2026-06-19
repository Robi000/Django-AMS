import { useCallback, useEffect, useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";

import MembershipApplicationDetail from "@/components/membership-applications/MembershipApplicationDetail";
import useMembershipAccess from "@/hooks/useMembershipAccess";
import membershipApplicationService from "@/services/membershipApplicationService";
import { parseApiError } from "@/utils/apiError";
import {
    getMembershipApplicationLockMessage,
    isMembershipApplicationLocked,
} from "@/utils/membershipApplicationStatus";
import notify from "@/utils/toast";
import "@/pages/membership/MembershipPages.css";
import "@/pages/membership-applications/MembershipApplicationsPage.css";

const getMembershipType = (user) =>
    user?.membership_type_label ?? user?.membership_type ?? "Not available";

const MembershipStatusPage = () => {
    const navigate = useNavigate();
    const queryClient = useQueryClient();
    const membershipAccess = useMembershipAccess();
    const [application, setApplication] = useState(null);
    const [detailLoading, setDetailLoading] = useState(false);
    const [detailError, setDetailError] = useState("");
    const [documents, setDocuments] = useState([]);
    const [documentsLoading, setDocumentsLoading] = useState(false);
    const [documentsError, setDocumentsError] = useState("");
    const [savingApplication, setSavingApplication] = useState(false);
    const [deletingDocumentId, setDeletingDocumentId] = useState(null);
    const [uploadingDocument, setUploadingDocument] = useState(false);
    const [, setEditingDetail] = useState(false);
    const user = membershipAccess.user;
    const firstApplication = membershipAccess.applications[0];

    const refreshApplication = useCallback(
        async (applicationId, forceDocumentFetch = false) => {
            if (!applicationId) {
                return;
            }

            setDetailLoading(true);
            setDetailError("");
            setDocumentsError("");

            try {
                const detail =
                    await membershipApplicationService.getApplication(applicationId);
                const detailDocuments = Array.isArray(detail.documents)
                    ? detail.documents
                    : [];
                setApplication(detail);
                setDocuments(detailDocuments);

                if (forceDocumentFetch || !Array.isArray(detail.documents)) {
                    setDocumentsLoading(true);

                    try {
                        const documentData =
                            await membershipApplicationService.getDocuments({
                                application: applicationId,
                            });
                        setDocuments(documentData.results);
                    } catch (error) {
                        const message = parseApiError(error).message;
                        setDocumentsError(message);
                        notify.error(message);
                    } finally {
                        setDocumentsLoading(false);
                    }
                }
            } catch (error) {
                const message = parseApiError(error).message;
                setDetailError(message);
                notify.error(message);
            } finally {
                setDetailLoading(false);
            }
        },
        []
    );

    useEffect(() => {
        if (firstApplication?.id && !membershipAccess.isAlreadyMember) {
            setApplication(firstApplication);
            setDocuments(
                Array.isArray(firstApplication.documents)
                    ? firstApplication.documents
                    : []
            );
            refreshApplication(firstApplication.id);
        }
    }, [firstApplication, membershipAccess.isAlreadyMember, refreshApplication]);

    useEffect(() => {
        if (
            !application?.id ||
            membershipAccess.isAlreadyMember ||
            isMembershipApplicationLocked(application)
        ) {
            return undefined;
        }

        const intervalId = window.setInterval(() => {
            refreshApplication(application.id);
        }, 30000);

        return () => window.clearInterval(intervalId);
    }, [
        application?.id,
        application?.status,
        membershipAccess.isAlreadyMember,
        refreshApplication,
    ]);

    if (membershipAccess.isLoading) {
        return (
            <section className="mem-page">
                <div className="mem-panel">
                    <p>Loading membership status...</p>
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

    if (membershipAccess.isAlreadyMember) {
        const memberRows = [
            ["Member number", user?.member_number],
            ["Membership type", getMembershipType(user)],
            ["Membership status", user?.membership_status],
            ["Active state", user?.is_active_member ? "Active" : "Not active"],
        ].filter(([, value]) => value !== null && value !== undefined && value !== "");

        return (
            <section className="mem-page" aria-labelledby="mem-status-title">
                <div className="mem-panel">
                    <p className="mem-kicker">Membership status</p>
                    <h1 id="mem-status-title">My Membership Status</h1>
                    <p>Your current member profile summary.</p>
                    <dl className="mem-summary">
                        {memberRows.map(([label, value]) => (
                            <div key={label}>
                                <dt>{label}</dt>
                                <dd>{value}</dd>
                            </div>
                        ))}
                    </dl>
                </div>
            </section>
        );
    }

    const handleUpdateApplication = async (applicationId, payload) => {
        if (isMembershipApplicationLocked(application)) {
            notify.error(getMembershipApplicationLockMessage(application));
            return;
        }

        setSavingApplication(true);

        try {
            await membershipApplicationService.partialUpdateApplication(
                applicationId,
                payload
            );
            notify.success("Membership application updated successfully.");
            await refreshApplication(applicationId);
            await queryClient.invalidateQueries({ queryKey: ["membership", "access"] });
        } catch (error) {
            const message = parseApiError(error).message;
            notify.error(message);
            throw error;
        } finally {
            setSavingApplication(false);
        }
    };

    const handleDeleteApplication = async (selectedApplication) => {
        if (isMembershipApplicationLocked(selectedApplication)) {
            notify.error(getMembershipApplicationLockMessage(selectedApplication));
            return;
        }

        const confirmed = window.confirm(
            "Are you sure you want to delete this membership application?"
        );

        if (!confirmed) {
            return;
        }

        try {
            await membershipApplicationService.deleteApplication(selectedApplication.id);
            notify.success("Membership application deleted successfully.");
            await queryClient.invalidateQueries({ queryKey: ["membership", "access"] });
            navigate("/dashboard/membership/apply", { replace: true });
        } catch (error) {
            notify.error(parseApiError(error).message);
        }
    };

    const handleUploadDocument = async (payload) => {
        if (isMembershipApplicationLocked(application)) {
            notify.error(getMembershipApplicationLockMessage(application));
            return;
        }

        setUploadingDocument(true);

        try {
            await membershipApplicationService.uploadDocument(payload);
            notify.success("Document uploaded successfully.");
            await refreshApplication(payload.applicationId, true);
            await queryClient.invalidateQueries({ queryKey: ["membership", "access"] });
        } catch (error) {
            const message = parseApiError(error).message;
            notify.error(message);
            throw error;
        } finally {
            setUploadingDocument(false);
        }
    };

    const handleDeleteDocument = async (document) => {
        if (isMembershipApplicationLocked(application)) {
            notify.error(getMembershipApplicationLockMessage(application));
            return;
        }

        const confirmed = window.confirm(
            "Are you sure you want to delete this document?"
        );

        if (!confirmed) {
            return;
        }

        setDeletingDocumentId(document.id);

        try {
            await membershipApplicationService.deleteDocument(document.id);
            notify.success("Document deleted successfully.");

            if (application?.id) {
                await refreshApplication(application.id, true);
            }

            await queryClient.invalidateQueries({ queryKey: ["membership", "access"] });
        } catch (error) {
            notify.error(parseApiError(error).message);
        } finally {
            setDeletingDocumentId(null);
        }
    };

    return (
        <div className="mem-app-page">
            <header className="mem-app-header">
                <p className="mem-app-kicker">Membership status</p>
                <h1>My Application Status</h1>
                <p>
                    Track your submitted membership application and manage supporting
                    documents.
                </p>
            </header>

            <MembershipApplicationDetail
                application={application}
                deletingDocumentId={deletingDocumentId}
                detailError={detailError}
                detailLoading={detailLoading}
                documents={documents}
                documentsError={documentsError}
                documentsLoading={documentsLoading}
                editMode={false}
                onDeleteApplication={handleDeleteApplication}
                onDeleteDocument={handleDeleteDocument}
                onEditingChange={setEditingDetail}
                onUpdateApplication={handleUpdateApplication}
                onUploadDocument={handleUploadDocument}
                saving={savingApplication}
                uploadingDocument={uploadingDocument}
            />
        </div>
    );
};

export default MembershipStatusPage;
