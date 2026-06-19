import { useCallback, useEffect, useMemo, useState } from "react";
import { Navigate } from "react-router-dom";
import { useQueryClient } from "@tanstack/react-query";

import MembershipApplicationDetail from "@/components/membership-applications/MembershipApplicationDetail";
import MembershipApplicationFilters from "@/components/membership-applications/MembershipApplicationFilters";
import MembershipApplicationList from "@/components/membership-applications/MembershipApplicationList";
import MembershipApplicationPagination from "@/components/membership-applications/MembershipApplicationPagination";
import useMembershipAccess from "@/hooks/useMembershipAccess";
import membershipApplicationService from "@/services/membershipApplicationService";
import { parseApiError } from "@/utils/apiError";
import {
    getMembershipApplicationLockMessage,
    isMembershipApplicationLocked,
} from "@/utils/membershipApplicationStatus";
import notify from "@/utils/toast";
import "@/pages/membership-applications/MembershipApplicationsPage.css";

const PAGE_SIZE = 10;
const DEFAULT_FILTERS = {
    search: "",
    status: "all",
    ordering: "-submitted_at",
};
const ACTIVE_STATUSES = new Set(["applied", "pending", "under_review"]);

const getCurrentDocuments = (application) =>
    Array.isArray(application?.documents) ? application.documents : [];

const mergeDocuments = (primaryDocuments = [], secondaryDocuments = []) => {
    const seen = new Set();

    return [...primaryDocuments, ...secondaryDocuments].filter((document) => {
        const key = document?.id ?? document?.file_url ?? document?.url ?? document?.file;

        if (!key) {
            return true;
        }

        if (seen.has(key)) {
            return false;
        }

        seen.add(key);
        return true;
    });
};

const MembershipApplicationsPage = ({ embedded = false }) => {
    const queryClient = useQueryClient();
    const membershipAccess = useMembershipAccess();
    const [applicationsResponse, setApplicationsResponse] = useState({
        count: 0,
        next: null,
        previous: null,
        results: [],
    });
    const [applicationsLoading, setApplicationsLoading] = useState(false);
    const [applicationsError, setApplicationsError] = useState("");
    const [filters, setFilters] = useState(DEFAULT_FILTERS);
    const [searchInput, setSearchInput] = useState("");
    const [page, setPage] = useState(1);
    const [selectedApplication, setSelectedApplication] = useState(null);
    const [selectedApplicationId, setSelectedApplicationId] = useState(null);
    const [detailMode, setDetailMode] = useState("view");
    const [detailLoading, setDetailLoading] = useState(false);
    const [detailError, setDetailError] = useState("");
    const [documents, setDocuments] = useState([]);
    const [documentsLoading, setDocumentsLoading] = useState(false);
    const [documentsError, setDocumentsError] = useState("");
    const [savingApplication, setSavingApplication] = useState(false);
    const [deletingApplicationId, setDeletingApplicationId] = useState(null);
    const [uploadingDocument, setUploadingDocument] = useState(false);
    const [deletingDocumentId, setDeletingDocumentId] = useState(null);
    const [editingDetail, setEditingDetail] = useState(false);
    const applications = applicationsResponse.results;

    const stats = useMemo(() => {
        const documentsOnPage = applications.reduce(
            (total, application) => total + getCurrentDocuments(application).length,
            0
        );
        const pendingOnPage = applications.filter((application) =>
            ACTIVE_STATUSES.has(application.status)
        ).length;

        return [
            ["Total returned", applicationsResponse.count],
            ["Pending on page", pendingOnPage],
            ["Documents on page", documentsOnPage],
            ["Selected", selectedApplication ? "Yes" : "No"],
        ];
    }, [applications, applicationsResponse.count, selectedApplication]);

    const hasActiveApplications = useMemo(
        () =>
            applications.some((application) =>
                ACTIVE_STATUSES.has(application.status)
            ),
        [applications]
    );

    const fetchApplications = useCallback(async () => {
        if (!membershipAccess.shouldShowApplicationList) {
            return;
        }

        setApplicationsLoading(true);
        setApplicationsError("");

        const params = {
            ordering: filters.ordering,
            page,
            page_size: PAGE_SIZE,
        };

        if (filters.search.trim()) {
            params.search = filters.search.trim();
        }

        if (filters.status !== "all") {
            params.status = filters.status;
        }

        try {
            const data = await membershipApplicationService.getApplications(params);
            setApplicationsResponse(data);
        } catch (error) {
            const message = parseApiError(error).message;
            setApplicationsError(message);
            notify.error(message);
        } finally {
            setApplicationsLoading(false);
        }
    }, [filters, membershipAccess.shouldShowApplicationList, page]);

    const refreshSelectedApplication = useCallback(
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
                const detailDocuments = getCurrentDocuments(detail);
                setSelectedApplication(detail);
                setSelectedApplicationId(detail.id);
                setDocuments(detailDocuments);

                if (forceDocumentFetch || !Array.isArray(detail.documents)) {
                    setDocumentsLoading(true);

                    try {
                        const documentData =
                            await membershipApplicationService.getDocuments({
                                application: applicationId,
                            });
                        setDocuments(
                            mergeDocuments(detailDocuments, documentData.results)
                        );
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
        fetchApplications();
    }, [fetchApplications]);

    useEffect(() => {
        const timeoutId = window.setTimeout(() => {
            setFilters((currentFilters) => ({
                ...currentFilters,
                search: searchInput,
            }));
        }, 400);

        return () => window.clearTimeout(timeoutId);
    }, [searchInput]);

    useEffect(() => {
        if (
            !membershipAccess.shouldShowApplicationList ||
            !hasActiveApplications ||
            editingDetail ||
            uploadingDocument ||
            savingApplication
        ) {
            return undefined;
        }

        const intervalId = window.setInterval(() => {
            fetchApplications();

            if (selectedApplicationId) {
                refreshSelectedApplication(selectedApplicationId);
            }
        }, 30000);

        return () => window.clearInterval(intervalId);
    }, [
        editingDetail,
        fetchApplications,
        hasActiveApplications,
        membershipAccess.shouldShowApplicationList,
        refreshSelectedApplication,
        savingApplication,
        selectedApplicationId,
        uploadingDocument,
    ]);

    if (membershipAccess.isLoading) {
        return (
            <section className="mem-app-card">
                <p className="mem-app-muted">Loading membership access...</p>
            </section>
        );
    }

    if (!membershipAccess.shouldShowApplicationList) {
        if (embedded) {
            return (
                <section className="mem-app-card">
                    <p className="mem-app-inline-error">
                        You do not have permission to view the membership
                        application list.
                    </p>
                </section>
            );
        }

        if (membershipAccess.canApply) {
            return <Navigate to="/dashboard/membership/apply" replace />;
        }

        if (
            membershipAccess.shouldShowMyApplication ||
            membershipAccess.isAlreadyMember
        ) {
            return <Navigate to="/dashboard/membership/status" replace />;
        }

        return (
            <section className="mem-app-card">
                <p className="mem-app-inline-error">
                    You do not have permission to view the membership application
                    list.
                </p>
            </section>
        );
    }

    const handleFilterChange = (name, value) => {
        setPage(1);

        if (name === "search") {
            setSearchInput(value);
            return;
        }

        setFilters((currentFilters) => ({
            ...currentFilters,
            [name]: value,
        }));
    };

    const handleClearFilters = () => {
        setSearchInput("");
        setFilters(DEFAULT_FILTERS);
        setPage(1);
    };

    const handleSelectApplication = async (application, mode = "view") => {
        setSelectedApplication(application);
        setSelectedApplicationId(application.id);
        setDocuments(getCurrentDocuments(application));
        setDetailMode(mode);
        await refreshSelectedApplication(application.id);
    };

    const handleUpdateApplication = async (applicationId, payload) => {
        const applicationToUpdate =
            selectedApplication?.id === applicationId
                ? selectedApplication
                : applications.find((application) => application.id === applicationId);

        if (isMembershipApplicationLocked(applicationToUpdate)) {
            notify.error(getMembershipApplicationLockMessage(applicationToUpdate));
            return;
        }

        setSavingApplication(true);

        try {
            await membershipApplicationService.partialUpdateApplication(
                applicationId,
                payload
            );
            notify.success("Membership application updated successfully.");
            await fetchApplications();
            await refreshSelectedApplication(applicationId);
            await queryClient.invalidateQueries({ queryKey: ["membership", "access"] });
        } catch (error) {
            const message = parseApiError(error).message;
            notify.error(message);
            throw error;
        } finally {
            setSavingApplication(false);
        }
    };

    const handleDeleteApplication = async (application) => {
        if (isMembershipApplicationLocked(application)) {
            notify.error(getMembershipApplicationLockMessage(application));
            return;
        }

        const confirmed = window.confirm(
            "Are you sure you want to delete this membership application?"
        );

        if (!confirmed) {
            return;
        }

        setDeletingApplicationId(application.id);

        try {
            await membershipApplicationService.deleteApplication(application.id);
            notify.success("Membership application deleted successfully.");

            if (selectedApplicationId === application.id) {
                setSelectedApplication(null);
                setSelectedApplicationId(null);
                setDocuments([]);
            }

            await fetchApplications();
            await queryClient.invalidateQueries({ queryKey: ["membership", "access"] });
        } catch (error) {
            const message = parseApiError(error).message;
            notify.error(message);
        } finally {
            setDeletingApplicationId(null);
        }
    };

    const handleUploadDocument = async (payload) => {
        if (isMembershipApplicationLocked(selectedApplication)) {
            notify.error(getMembershipApplicationLockMessage(selectedApplication));
            return;
        }

        setUploadingDocument(true);

        try {
            await membershipApplicationService.uploadDocument(payload);
            notify.success("Document uploaded successfully.");
            await refreshSelectedApplication(payload.applicationId, true);
            await fetchApplications();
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
        if (isMembershipApplicationLocked(selectedApplication)) {
            notify.error(getMembershipApplicationLockMessage(selectedApplication));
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

            if (selectedApplicationId) {
                await refreshSelectedApplication(selectedApplicationId, true);
            }

            await fetchApplications();
            await queryClient.invalidateQueries({ queryKey: ["membership", "access"] });
        } catch (error) {
            const message = parseApiError(error).message;
            notify.error(message);
        } finally {
            setDeletingDocumentId(null);
        }
    };

    return (
        <div className="mem-app-page">
            {!embedded ? (
                <header className="mem-app-header">
                    <p className="mem-app-kicker">Membership governance</p>
                    <h1>Membership Application List</h1>
                    <p>
                        Review applications returned by the backend and inspect
                        supporting documents.
                    </p>
                </header>
            ) : null}

            <section className="mem-app-stats" aria-label="Application summary">
                {stats.map(([label, value]) => (
                    <div className="mem-app-stat" key={label}>
                        <span>{label}</span>
                        <strong>{value}</strong>
                    </div>
                ))}
            </section>

            <MembershipApplicationFilters
                disabled={applicationsLoading}
                filters={filters}
                onClear={handleClearFilters}
                onFilterChange={handleFilterChange}
                search={searchInput}
            />

            <MembershipApplicationList
                applications={applications}
                deletingId={deletingApplicationId}
                error={applicationsError}
                isGovernanceUser
                loading={applicationsLoading}
                onDelete={handleDeleteApplication}
                onSelect={handleSelectApplication}
                selectedApplicationId={selectedApplicationId}
            />

            <MembershipApplicationPagination
                count={applicationsResponse.count}
                loading={applicationsLoading}
                onPageChange={setPage}
                page={page}
                pageSize={PAGE_SIZE}
            />

            <MembershipApplicationDetail
                application={selectedApplication}
                deletingDocumentId={deletingDocumentId}
                detailError={detailError}
                detailLoading={detailLoading}
                documents={documents}
                documentsError={documentsError}
                documentsLoading={documentsLoading}
                editMode={detailMode === "edit"}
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

export default MembershipApplicationsPage;
