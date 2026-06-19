import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import AdmissionApplicationList from "@/components/membership-admission-voting/AdmissionApplicationList";
import AdmissionApplicationPopover from "@/components/membership-admission-voting/AdmissionApplicationPopover";
import AdmissionPagination from "@/components/membership-admission-voting/AdmissionPagination";
import AdmissionVotingFilters from "@/components/membership-admission-voting/AdmissionVotingFilters";
import admissionVotingService from "@/services/admissionVotingService";
import useAuthStore from "@/store/authStore";
import { parseApiError } from "@/utils/apiError";
import { canVoteOnApprovals } from "@/utils/governanceAccess";
import notify from "@/utils/toast";
import "@/pages/membership-admission-voting/AdmissionVotingPage.css";

const PAGE_SIZE = 10;
const DEFAULT_FILTERS = {
    search: "",
    status: "all",
    ordering: "-submitted_at",
};

const isDuplicateVoteError = (message) => {
    const normalized = message.toLowerCase();
    return normalized.includes("already voted");
};

const isResolvedVoteError = (message) => {
    const normalized = message.toLowerCase();
    return (
        normalized.includes("already resolved") ||
        normalized.includes("resolved approval requests cannot be voted")
    );
};

const isPermissionError = (errorInfo) => {
    const message = errorInfo.message.toLowerCase();
    return (
        errorInfo.status === 403 ||
        message.includes("permission") ||
        message.includes("only committee members may vote")
    );
};

const getApplicationsQueryParams = (filters, page) => {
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

    return params;
};

const AdmissionVotingPage = () => {
    const queryClient = useQueryClient();
    const user = useAuthStore((state) => state.user);
    const isGovernanceUser = canVoteOnApprovals(user);
    const [filters, setFilters] = useState(DEFAULT_FILTERS);
    const [searchInput, setSearchInput] = useState("");
    const [page, setPage] = useState(1);
    const [selectedApplication, setSelectedApplication] = useState(null);
    const [votedRequestIds, setVotedRequestIds] = useState(() => new Set());
    const [blockedRequestIds, setBlockedRequestIds] = useState(() => new Set());
    const [hideVotingControls, setHideVotingControls] = useState(false);
    const selectedApplicationId = selectedApplication?.id;

    useEffect(() => {
        const timeoutId = window.setTimeout(() => {
            setFilters((currentFilters) => ({
                ...currentFilters,
                search: searchInput,
            }));
            setPage(1);
        }, 400);

        return () => window.clearTimeout(timeoutId);
    }, [searchInput]);

    const applicationsQuery = useQuery({
        queryKey: ["membership", "admission-voting", "applications", filters, page],
        queryFn: () =>
            admissionVotingService.getApplications(
                getApplicationsQueryParams(filters, page)
            ),
        enabled: isGovernanceUser,
    });

    const detailQuery = useQuery({
        queryKey: [
            "membership",
            "admission-voting",
            "application",
            selectedApplicationId,
        ],
        queryFn: () => admissionVotingService.getApplication(selectedApplicationId),
        enabled: Boolean(isGovernanceUser && selectedApplicationId),
        staleTime: 0,
    });

    const voteMutation = useMutation({
        mutationFn: admissionVotingService.submitVote,
    });

    const applicationsResponse = applicationsQuery.data ?? {
        count: 0,
        next: null,
        previous: null,
        results: [],
    };
    const applications = applicationsResponse.results;
    const selectedApplicationDetail = detailQuery.data ?? selectedApplication;
    const listError = applicationsQuery.error
        ? parseApiError(applicationsQuery.error)
        : null;
    const detailError = detailQuery.error ? parseApiError(detailQuery.error) : null;
    const filtersActive = Boolean(
        filters.search.trim() ||
            filters.status !== DEFAULT_FILTERS.status ||
            filters.ordering !== DEFAULT_FILTERS.ordering
    );
    const listPermissionDenied = listError && isPermissionError(listError);

    const guidanceStats = useMemo(
        () => [
            ["Returned", applicationsResponse.count],
            ["Page size", PAGE_SIZE],
            ["Page", page],
        ],
        [applicationsResponse.count, page]
    );

    if (!isGovernanceUser) {
        return (
            <section className="mem-vote-page">
                <div className="mem-vote-card">
                    <p className="mem-vote-kicker">Restricted workspace</p>
                    <h1>Admission Voting</h1>
                    <p className="mem-vote-muted">
                        Admission voting is available only to committee members and
                        superusers.
                    </p>
                    <div className="mem-vote-link-row">
                        <Link
                            className="mem-vote-button mem-vote-button-secondary"
                            to="/dashboard/membership/status"
                        >
                            Go to membership status
                        </Link>
                        <Link
                            className="mem-vote-button mem-vote-button-secondary"
                            to="/dashboard"
                        >
                            Go to dashboard
                        </Link>
                    </div>
                </div>
            </section>
        );
    }

    if (listPermissionDenied) {
        return (
            <section className="mem-vote-page">
                <div className="mem-vote-card">
                    <p className="mem-vote-kicker">Permission required</p>
                    <h1>Admission Voting</h1>
                    <p className="mem-vote-inline-error">{listError.message}</p>
                    <p className="mem-vote-muted">
                        The backend did not allow this account to view the admission
                        voting application list.
                    </p>
                    <Link
                        className="mem-vote-button mem-vote-button-secondary"
                        to="/dashboard/membership/status"
                    >
                        Go to membership status
                    </Link>
                </div>
            </section>
        );
    }

    const handleFilterChange = (name, value) => {
        if (name === "search") {
            setSearchInput(value);
            return;
        }

        setFilters((currentFilters) => ({
            ...currentFilters,
            [name]: value,
        }));
        setPage(1);
    };

    const handleClearFilters = () => {
        setSearchInput("");
        setFilters(DEFAULT_FILTERS);
        setPage(1);
    };

    const handleSelectApplication = (application) => {
        setSelectedApplication(application);
    };

    const handleClosePopover = () => {
        if (!voteMutation.isPending) {
            setSelectedApplication(null);
        }
    };

    const refreshVotingData = async () => {
        await applicationsQuery.refetch();

        if (selectedApplicationId) {
            await queryClient.invalidateQueries({
                queryKey: [
                    "membership",
                    "admission-voting",
                    "application",
                    selectedApplicationId,
                ],
            });
        }
    };

    const handleSubmitVote = async (payload) => {
        try {
            await voteMutation.mutateAsync(payload);
            setVotedRequestIds((currentIds) => {
                const nextIds = new Set(currentIds);
                nextIds.add(payload.approval_request);
                return nextIds;
            });
            notify.success("Admission vote submitted successfully.");
            await queryClient.invalidateQueries({
                queryKey: ["membership", "admission-voting", "applications"],
            });
            await queryClient.invalidateQueries({
                queryKey: ["membership", "access"],
            });
            setSelectedApplication(null);
        } catch (error) {
            const errorInfo = parseApiError(error);

            if (isDuplicateVoteError(errorInfo.message)) {
                setBlockedRequestIds((currentIds) => {
                    const nextIds = new Set(currentIds);
                    nextIds.add(payload.approval_request);
                    return nextIds;
                });
                notify.error("You have already voted on this approval request.");
                await refreshVotingData();
                return;
            }

            if (isResolvedVoteError(errorInfo.message)) {
                setBlockedRequestIds((currentIds) => {
                    const nextIds = new Set(currentIds);
                    nextIds.add(payload.approval_request);
                    return nextIds;
                });
                notify.error("This approval request is already resolved.");
                await refreshVotingData();
                return;
            }

            if (isPermissionError(errorInfo)) {
                setHideVotingControls(true);
                notify.error(errorInfo.message);
                return;
            }

            notify.error(errorInfo.message);
        }
    };

    return (
        <div className="mem-vote-page">
            <header className="mem-vote-header">
                <p className="mem-vote-kicker">Membership governance</p>
                <h1>Admission Voting</h1>
                <p>
                    Review membership applications returned by the backend and submit
                    one immutable committee vote per approval request.
                </p>
            </header>

            <section className="mem-vote-card mem-vote-guidance">
                <div>
                    <h2>Voting guidance</h2>
                    <p>
                        Open an application to review applicant information,
                        documents, and approval request details before voting.
                    </p>
                </div>
                <dl className="mem-vote-stats" aria-label="Admission voting summary">
                    {guidanceStats.map(([label, value]) => (
                        <div key={label}>
                            <dt>{label}</dt>
                            <dd>{value}</dd>
                        </div>
                    ))}
                </dl>
            </section>

            <AdmissionVotingFilters
                disabled={applicationsQuery.isLoading}
                filters={filters}
                onClear={handleClearFilters}
                onFilterChange={handleFilterChange}
                onRefresh={() => applicationsQuery.refetch()}
                refreshing={applicationsQuery.isFetching && !applicationsQuery.isLoading}
                search={searchInput}
            />

            <AdmissionApplicationList
                applications={applications}
                blockedRequestIds={blockedRequestIds}
                error={listError?.message ?? ""}
                filtersActive={filtersActive}
                loading={applicationsQuery.isLoading}
                onSelect={handleSelectApplication}
                selectedApplicationId={selectedApplicationId}
                votedRequestIds={votedRequestIds}
            />

            <AdmissionPagination
                count={applicationsResponse.count}
                loading={applicationsQuery.isFetching}
                onPageChange={setPage}
                page={page}
                pageSize={PAGE_SIZE}
            />

            {selectedApplication ? (
                <AdmissionApplicationPopover
                    application={selectedApplicationDetail}
                    blockedRequestIds={blockedRequestIds}
                    detailError={detailError?.message ?? ""}
                    detailLoading={detailQuery.isLoading}
                    hideVotingControls={hideVotingControls}
                    onClose={handleClosePopover}
                    onSubmitVote={handleSubmitVote}
                    submitting={voteMutation.isPending}
                    votedRequestIds={votedRequestIds}
                />
            ) : null}
        </div>
    );
};

export default AdmissionVotingPage;
