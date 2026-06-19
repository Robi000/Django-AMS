import { useQuery } from "@tanstack/react-query";

import membershipApplicationService from "@/services/membershipApplicationService";
import useAuthStore from "@/store/authStore";

const ACCESS_QUERY_PARAMS = {
    ordering: "-submitted_at",
    page_size: 10,
};
const OPEN_APPLICATION_STATUSES = new Set([
    "applied",
    "pending",
    "under_review",
    "approved",
    "active",
]);

const getApplications = (response) => response?.results ?? [];

const isPastDate = (value) => {
    if (!value) {
        return false;
    }

    const date = new Date(value);
    return !Number.isNaN(date.getTime()) && date.getTime() <= Date.now();
};

const canReapplyFromApplication = (application) =>
    Boolean(
        application?.status === "rejected" &&
            (application?.can_reapply ||
                isPastDate(application?.reapply_available_at))
    );

export const deriveMembershipAccess = (user, response) => {
    const applications = getApplications(response);
    const hasExistingApplication = applications.length > 0;
    const hasMultipleApplications = applications.length > 1;
    const latestApplication = applications[0] ?? null;
    const hasOpenApplication = applications.some((application) =>
        OPEN_APPLICATION_STATUSES.has(application?.status)
    );
    const canReapply = applications.some(canReapplyFromApplication);
    const rejectedApplication = applications.find(
        (application) => application?.status === "rejected"
    );
    const isGovernanceUser = Boolean(
        user?.is_committee_member || user?.is_super_admin || user?.is_superuser
    );
    const isAlreadyMember = Boolean(
        user?.is_member || user?.is_active_member || user?.member_id
    );
    const canApply =
        !isGovernanceUser &&
        !isAlreadyMember &&
        (!hasExistingApplication || (!hasOpenApplication && canReapply));
    const shouldShowMyApplication =
        !isGovernanceUser && hasExistingApplication && !canApply;
    const shouldShowApplicationList = isGovernanceUser;

    return {
        applications,
        canReapply,
        canApply,
        hasExistingApplication,
        hasMultipleApplications,
        hasOpenApplication,
        isAlreadyMember,
        isGovernanceUser,
        latestApplication,
        rejectedApplication,
        shouldShowApplicationList,
        shouldShowMyApplication,
    };
};

export const useMembershipAccess = () => {
    const user = useAuthStore((state) => state.user);
    const hasSavedGovernanceRole = Boolean(
        user?.is_committee_member || user?.is_super_admin
    );
    const query = useQuery({
        queryKey: ["membership", "access", user?.id ?? user?.email ?? "user"],
        queryFn: () =>
            membershipApplicationService.getApplications(ACCESS_QUERY_PARAMS),
        enabled: Boolean(user && !hasSavedGovernanceRole),
        staleTime: 1000 * 60,
        refetchOnWindowFocus: false,
    });

    return {
        ...query,
        ...deriveMembershipAccess(user, query.data),
        user,
    };
};

export default useMembershipAccess;
