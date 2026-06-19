import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "react-router-dom";

import MembershipApplicationsPage from "@/pages/membership-applications/MembershipApplicationsPage";
import MembershipTypesManagementPage from "@/pages/membership-types/MembershipTypesManagementPage";
import membershipApplicationService from "@/services/membershipApplicationService";
import membershipManagementService from "@/services/membershipManagementService";
import membershipTypeService from "@/services/membershipTypeService";
import useAuthStore from "@/store/authStore";
import { parseApiError } from "@/utils/apiError";
import { canManageMembershipTypes } from "@/utils/governanceAccess";
import "@/pages/membership-management/MembershipManagementPage.css";

const PAGE_SIZE = 10;
const TAB_KEYS = ["applications", "members", "types", "renewals"];
const DEFAULT_MEMBER_FILTERS = {
    membership_type: "all",
    ordering: "member_number",
    search: "",
    status: "all",
};
const DEFAULT_RENEWAL_FILTERS = {
    ordering: "-created_at",
    payment_status: "all",
    renewal_status: "all",
    search: "",
};

const addDays = (date, days) => {
    const nextDate = new Date(date);
    nextDate.setDate(nextDate.getDate() + days);
    return nextDate;
};

const toDateParam = (date) => date.toISOString().slice(0, 10);

const formatDate = (value) => {
    if (!value) {
        return "Not available";
    }

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return value;
    }

    return new Intl.DateTimeFormat(undefined, {
        day: "2-digit",
        month: "short",
        year: "numeric",
    }).format(date);
};

const formatStatus = (value) => {
    if (!value) {
        return "Unknown";
    }

    return String(value)
        .replace(/_/g, " ")
        .replace(/\b\w/g, (letter) => letter.toUpperCase());
};

const getUserName = (user) => {
    const fullName = [user?.first_name, user?.last_name]
        .filter(Boolean)
        .join(" ");

    return fullName || user?.email || "Not available";
};

const getMembershipTypeName = (record) =>
    record?.membership_type_detail?.name ??
    record?.membership_type_detail?.label ??
    record?.membership_type ??
    "Not available";

const useDebouncedSearch = (initialValue = "") => {
    const [input, setInput] = useState(initialValue);
    const [search, setSearch] = useState(initialValue);

    useEffect(() => {
        const timeoutId = window.setTimeout(() => setSearch(input), 350);
        return () => window.clearTimeout(timeoutId);
    }, [input]);

    return { input, search, setInput, setSearch };
};

const buildMemberParams = (filters, page) => {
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

    if (filters.membership_type !== "all") {
        params.membership_type = filters.membership_type;
    }

    return params;
};

const buildRenewalParams = (filters, page) => {
    const params = {
        ordering: filters.ordering,
        page,
        page_size: PAGE_SIZE,
    };

    if (filters.search.trim()) {
        params.search = filters.search.trim();
    }

    if (filters.payment_status !== "all") {
        params.payment_status = filters.payment_status;
    }

    if (filters.renewal_status !== "all") {
        params.renewal_status = filters.renewal_status;
    }

    return params;
};

const SummaryCards = ({ summary, loading, error }) => {
    const cards = [
        ["Total Members", summary?.totalMembers ?? 0],
        ["Active Members", summary?.activeMembers ?? 0],
        ["Pending Applications", summary?.pendingApplications ?? 0],
        ["Expiring Soon", summary?.expiringSoon ?? 0],
        ["Membership Types", summary?.membershipTypes ?? 0],
        ["Renewals Due", summary?.renewalsDue ?? 0],
    ];

    if (error) {
        return (
            <section className="mem-mgmt-card">
                <p className="mem-mgmt-inline-error">
                    {parseApiError(error).message}
                </p>
            </section>
        );
    }

    return (
        <section className="mem-mgmt-summary" aria-label="Membership summary">
            {cards.map(([label, value]) => (
                <article className="mem-mgmt-summary-card" key={label}>
                    <span>{label}</span>
                    <strong>{loading ? "..." : value}</strong>
                </article>
            ))}
        </section>
    );
};

const StatusBadge = ({ status }) => (
    <span className="mem-mgmt-status">{formatStatus(status)}</span>
);

const MembersTab = () => {
    const [filters, setFilters] = useState(DEFAULT_MEMBER_FILTERS);
    const [page, setPage] = useState(1);
    const [selectedMember, setSelectedMember] = useState(null);
    const search = useDebouncedSearch("");

    useEffect(() => {
        setFilters((currentFilters) => ({
            ...currentFilters,
            search: search.search,
        }));
        setPage(1);
    }, [search.search]);

    const memberTypesQuery = useQuery({
        queryKey: ["membership-management", "member-type-filter"],
        queryFn: () =>
            membershipTypeService.getTypes({
                ordering: "display_order,name",
                page_size: 100,
            }),
    });

    const membersQuery = useQuery({
        queryKey: ["membership-management", "members", filters, page],
        queryFn: () =>
            membershipManagementService.getMembers(
                buildMemberParams(filters, page)
            ),
    });

    const membersResponse = membersQuery.data ?? { count: 0, results: [] };
    const members = membersResponse.results;
    const totalPages = Math.max(
        1,
        Math.ceil((membersResponse.count || 0) / PAGE_SIZE)
    );

    const updateFilter = (name, value) => {
        setFilters((currentFilters) => ({
            ...currentFilters,
            [name]: value,
        }));
        setPage(1);
    };

    return (
        <div className="mem-mgmt-panel-stack">
            <section className="mem-mgmt-card">
                <div className="mem-mgmt-section-heading">
                    <div>
                        <h2>Members</h2>
                        <p>Review active and historical member records.</p>
                    </div>
                    <button
                        className="mem-mgmt-secondary-button"
                        type="button"
                        disabled={membersQuery.isFetching}
                        onClick={() => membersQuery.refetch()}
                    >
                        Refresh
                    </button>
                </div>

                <div className="mem-mgmt-filter-grid">
                    <label className="mem-mgmt-field">
                        <span>Search</span>
                        <input
                            type="search"
                            value={search.input}
                            disabled={membersQuery.isLoading}
                            onChange={(event) =>
                                search.setInput(event.target.value)
                            }
                            placeholder="Member number, email, or name"
                        />
                    </label>

                    <label className="mem-mgmt-field">
                        <span>Status</span>
                        <select
                            value={filters.status}
                            disabled={membersQuery.isLoading}
                            onChange={(event) =>
                                updateFilter("status", event.target.value)
                            }
                        >
                            <option value="all">All</option>
                            <option value="active">Active</option>
                            <option value="suspended">Suspended</option>
                            <option value="expired">Expired</option>
                        </select>
                    </label>

                    <label className="mem-mgmt-field">
                        <span>Membership Type</span>
                        <select
                            value={filters.membership_type}
                            disabled={
                                membersQuery.isLoading ||
                                memberTypesQuery.isLoading
                            }
                            onChange={(event) =>
                                updateFilter(
                                    "membership_type",
                                    event.target.value
                                )
                            }
                        >
                            <option value="all">All</option>
                            {(memberTypesQuery.data?.results ?? []).map((type) => (
                                <option key={type.id} value={type.id}>
                                    {type.name}
                                </option>
                            ))}
                        </select>
                    </label>

                    <label className="mem-mgmt-field">
                        <span>Sort</span>
                        <select
                            value={filters.ordering}
                            disabled={membersQuery.isLoading}
                            onChange={(event) =>
                                updateFilter("ordering", event.target.value)
                            }
                        >
                            <option value="member_number">Member number</option>
                            <option value="-created_at">Newest registered</option>
                            <option value="created_at">Oldest registered</option>
                            <option value="expiry_date">Expiry date</option>
                            <option value="status">Status</option>
                        </select>
                    </label>
                </div>
            </section>

            <section className="mem-mgmt-card">
                <div className="mem-mgmt-section-heading">
                    <h2>Member Directory</h2>
                    <p>
                        {membersQuery.isFetching
                            ? "Refreshing members..."
                            : `${membersResponse.count} records returned.`}
                    </p>
                </div>

                {membersQuery.error ? (
                    <p className="mem-mgmt-inline-error">
                        {parseApiError(membersQuery.error).message}
                    </p>
                ) : null}

                {membersQuery.isLoading ? (
                    <p className="mem-mgmt-muted">Loading members...</p>
                ) : null}

                {!membersQuery.isLoading && members.length === 0 ? (
                    <p className="mem-mgmt-muted">
                        No members match the current filters.
                    </p>
                ) : null}

                {members.length > 0 ? (
                    <div className="mem-mgmt-table-wrap">
                        <table className="mem-mgmt-table">
                            <thead>
                                <tr>
                                    <th scope="col">Member Number</th>
                                    <th scope="col">Name</th>
                                    <th scope="col">Membership Type</th>
                                    <th scope="col">Status</th>
                                    <th scope="col">Expiry Date</th>
                                    <th scope="col">Committee Status</th>
                                    <th scope="col">Registration Date</th>
                                    <th scope="col">Actions</th>
                                </tr>
                            </thead>
                            <tbody>
                                {members.map((member) => (
                                    <tr key={member.id}>
                                        <td>
                                            <strong>{member.member_number}</strong>
                                        </td>
                                        <td>{getUserName(member.user)}</td>
                                        <td>{getMembershipTypeName(member)}</td>
                                        <td>
                                            <StatusBadge status={member.status} />
                                        </td>
                                        <td>{formatDate(member.expiry_date)}</td>
                                        <td>
                                            {member.user?.is_committee_member
                                                ? formatStatus(
                                                      member.user
                                                          ?.committee_position_label ??
                                                          member.user
                                                              ?.committee_position
                                                  )
                                                : "No"}
                                        </td>
                                        <td>
                                            {formatDate(
                                                member.join_date ??
                                                    member.created_at
                                            )}
                                        </td>
                                        <td>
                                            <div className="mem-mgmt-action-row">
                                                <button
                                                    className="mem-mgmt-text-button"
                                                    type="button"
                                                    onClick={() =>
                                                        setSelectedMember(member)
                                                    }
                                                >
                                                    View Details
                                                </button>
                                                <button
                                                    className="mem-mgmt-text-button"
                                                    type="button"
                                                    onClick={() =>
                                                        setSelectedMember(member)
                                                    }
                                                >
                                                    View Documents
                                                </button>
                                                <button
                                                    className="mem-mgmt-text-button"
                                                    type="button"
                                                    onClick={() =>
                                                        setSelectedMember(member)
                                                    }
                                                >
                                                    View Renewals
                                                </button>
                                                <button
                                                    className="mem-mgmt-text-button"
                                                    type="button"
                                                    disabled
                                                >
                                                    Suspend
                                                </button>
                                                <button
                                                    className="mem-mgmt-text-button"
                                                    type="button"
                                                    disabled
                                                >
                                                    Activate
                                                </button>
                                            </div>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                ) : null}
            </section>

            <nav className="mem-mgmt-pagination" aria-label="Member pages">
                <span>
                    Page {page} of {totalPages}
                </span>
                <div className="mem-mgmt-action-row">
                    <button
                        className="mem-mgmt-secondary-button"
                        type="button"
                        disabled={page <= 1 || membersQuery.isFetching}
                        onClick={() => setPage((currentPage) => currentPage - 1)}
                    >
                        Previous
                    </button>
                    <button
                        className="mem-mgmt-secondary-button"
                        type="button"
                        disabled={page >= totalPages || membersQuery.isFetching}
                        onClick={() => setPage((currentPage) => currentPage + 1)}
                    >
                        Next
                    </button>
                </div>
            </nav>

            <MemberDetailPanel member={selectedMember} />
        </div>
    );
};

const MemberDetailPanel = ({ member }) => {
    if (!member) {
        return (
            <section className="mem-mgmt-card">
                <h2>Member Detail</h2>
                <p className="mem-mgmt-muted">
                    Select a member to inspect membership, document, and renewal
                    records.
                </p>
            </section>
        );
    }

    return (
        <section className="mem-mgmt-card">
            <div className="mem-mgmt-section-heading">
                <div>
                    <h2>{member.member_number}</h2>
                    <p>{getUserName(member.user)}</p>
                </div>
                <StatusBadge status={member.status} />
            </div>

            <dl className="mem-mgmt-detail-grid">
                <div>
                    <dt>Membership Type</dt>
                    <dd>{getMembershipTypeName(member)}</dd>
                </div>
                <div>
                    <dt>Payment Status</dt>
                    <dd>{formatStatus(member.payment_status)}</dd>
                </div>
                <div>
                    <dt>Join Date</dt>
                    <dd>{formatDate(member.join_date)}</dd>
                </div>
                <div>
                    <dt>Expiry Date</dt>
                    <dd>{formatDate(member.expiry_date)}</dd>
                </div>
            </dl>

            <div className="mem-mgmt-split">
                <div>
                    <h3>Documents</h3>
                    {member.documents?.length ? (
                        <ul className="mem-mgmt-simple-list">
                            {member.documents.map((document) => (
                                <li key={document.id}>
                                    <strong>{document.document_type}</strong>
                                    <span>
                                        {formatStatus(document.verified_status)}
                                    </span>
                                </li>
                            ))}
                        </ul>
                    ) : (
                        <p className="mem-mgmt-muted">No documents found.</p>
                    )}
                </div>
                <div>
                    <h3>Renewals</h3>
                    {member.renewals?.length ? (
                        <ul className="mem-mgmt-simple-list">
                            {member.renewals.map((renewal) => (
                                <li key={renewal.id}>
                                    <strong>{renewal.renewal_period}</strong>
                                    <span>{formatStatus(renewal.renewal_status)}</span>
                                </li>
                            ))}
                        </ul>
                    ) : (
                        <p className="mem-mgmt-muted">No renewals found.</p>
                    )}
                </div>
            </div>
        </section>
    );
};

const RenewalsTab = () => {
    const [filters, setFilters] = useState(DEFAULT_RENEWAL_FILTERS);
    const [page, setPage] = useState(1);
    const [selectedRenewal, setSelectedRenewal] = useState(null);
    const search = useDebouncedSearch("");

    useEffect(() => {
        setFilters((currentFilters) => ({
            ...currentFilters,
            search: search.search,
        }));
        setPage(1);
    }, [search.search]);

    const renewalsQuery = useQuery({
        queryKey: ["membership-management", "renewals", filters, page],
        queryFn: () =>
            membershipManagementService.getRenewals(
                buildRenewalParams(filters, page)
            ),
    });

    const renewalMembersQuery = useQuery({
        queryKey: ["membership-management", "renewal-member-map"],
        queryFn: () =>
            membershipManagementService.getMembers({
                page_size: 100,
                ordering: "member_number",
            }),
    });

    const memberMap = useMemo(() => {
        const map = new Map();
        (renewalMembersQuery.data?.results ?? []).forEach((member) => {
            map.set(String(member.id), member);
        });
        return map;
    }, [renewalMembersQuery.data?.results]);

    const renewalsResponse = renewalsQuery.data ?? { count: 0, results: [] };
    const renewals = renewalsResponse.results;
    const totalPages = Math.max(
        1,
        Math.ceil((renewalsResponse.count || 0) / PAGE_SIZE)
    );

    const updateFilter = (name, value) => {
        setFilters((currentFilters) => ({
            ...currentFilters,
            [name]: value,
        }));
        setPage(1);
    };

    return (
        <div className="mem-mgmt-panel-stack">
            <section className="mem-mgmt-card">
                <div className="mem-mgmt-section-heading">
                    <div>
                        <h2>Renewals</h2>
                        <p>Track renewal requests, payment state, and workflow state.</p>
                    </div>
                    <button
                        className="mem-mgmt-secondary-button"
                        type="button"
                        disabled={renewalsQuery.isFetching}
                        onClick={() => renewalsQuery.refetch()}
                    >
                        Refresh
                    </button>
                </div>

                <div className="mem-mgmt-filter-grid">
                    <label className="mem-mgmt-field">
                        <span>Search</span>
                        <input
                            type="search"
                            value={search.input}
                            disabled={renewalsQuery.isLoading}
                            onChange={(event) =>
                                search.setInput(event.target.value)
                            }
                            placeholder="Member number or email"
                        />
                    </label>

                    <label className="mem-mgmt-field">
                        <span>Payment</span>
                        <select
                            value={filters.payment_status}
                            disabled={renewalsQuery.isLoading}
                            onChange={(event) =>
                                updateFilter(
                                    "payment_status",
                                    event.target.value
                                )
                            }
                        >
                            <option value="all">All</option>
                            <option value="pending">Pending</option>
                            <option value="paid">Paid</option>
                            <option value="not_required">Not Required</option>
                            <option value="failed">Failed</option>
                        </select>
                    </label>

                    <label className="mem-mgmt-field">
                        <span>Renewal Status</span>
                        <select
                            value={filters.renewal_status}
                            disabled={renewalsQuery.isLoading}
                            onChange={(event) =>
                                updateFilter(
                                    "renewal_status",
                                    event.target.value
                                )
                            }
                        >
                            <option value="all">All</option>
                            <option value="pending">Pending</option>
                            <option value="completed">Completed</option>
                            <option value="cancelled">Cancelled</option>
                        </select>
                    </label>

                    <label className="mem-mgmt-field">
                        <span>Sort</span>
                        <select
                            value={filters.ordering}
                            disabled={renewalsQuery.isLoading}
                            onChange={(event) =>
                                updateFilter("ordering", event.target.value)
                            }
                        >
                            <option value="-created_at">Newest created</option>
                            <option value="created_at">Oldest created</option>
                            <option value="payment_status">Payment status</option>
                            <option value="renewal_status">Renewal status</option>
                        </select>
                    </label>
                </div>
            </section>

            <section className="mem-mgmt-card">
                <div className="mem-mgmt-section-heading">
                    <h2>Renewal Requests</h2>
                    <p>
                        {renewalsQuery.isFetching
                            ? "Refreshing renewals..."
                            : `${renewalsResponse.count} records returned.`}
                    </p>
                </div>

                {renewalsQuery.error ? (
                    <p className="mem-mgmt-inline-error">
                        {parseApiError(renewalsQuery.error).message}
                    </p>
                ) : null}

                {renewalsQuery.isLoading ? (
                    <p className="mem-mgmt-muted">Loading renewals...</p>
                ) : null}

                {!renewalsQuery.isLoading && renewals.length === 0 ? (
                    <p className="mem-mgmt-muted">
                        No renewals match the current filters.
                    </p>
                ) : null}

                {renewals.length > 0 ? (
                    <div className="mem-mgmt-table-wrap">
                        <table className="mem-mgmt-table">
                            <thead>
                                <tr>
                                    <th scope="col">Member</th>
                                    <th scope="col">Membership Type</th>
                                    <th scope="col">Current Expiry</th>
                                    <th scope="col">Requested Renewal</th>
                                    <th scope="col">Status</th>
                                    <th scope="col">Approval Status</th>
                                    <th scope="col">Actions</th>
                                </tr>
                            </thead>
                            <tbody>
                                {renewals.map((renewal) => {
                                    const member = memberMap.get(
                                        String(renewal.member)
                                    );

                                    return (
                                        <tr key={renewal.id}>
                                            <td>
                                                <strong>
                                                    {member?.member_number ??
                                                        renewal.member}
                                                </strong>
                                                <span className="mem-mgmt-cell-subtext">
                                                    {member?.user?.email ?? ""}
                                                </span>
                                            </td>
                                            <td>{getMembershipTypeName(member)}</td>
                                            <td>
                                                {formatDate(member?.expiry_date)}
                                            </td>
                                            <td>
                                                {formatDate(renewal.period_start)} -{" "}
                                                {formatDate(renewal.period_end)}
                                            </td>
                                            <td>
                                                <StatusBadge
                                                    status={renewal.renewal_status}
                                                />
                                            </td>
                                            <td>
                                                <StatusBadge
                                                    status={renewal.payment_status}
                                                />
                                            </td>
                                            <td>
                                                <div className="mem-mgmt-action-row">
                                                    <button
                                                        className="mem-mgmt-text-button"
                                                        type="button"
                                                        onClick={() =>
                                                            setSelectedRenewal({
                                                                ...renewal,
                                                                member_detail:
                                                                    member,
                                                            })
                                                        }
                                                    >
                                                        View
                                                    </button>
                                                    <button
                                                        className="mem-mgmt-text-button"
                                                        type="button"
                                                        disabled
                                                    >
                                                        Process
                                                    </button>
                                                </div>
                                            </td>
                                        </tr>
                                    );
                                })}
                            </tbody>
                        </table>
                    </div>
                ) : null}
            </section>

            <nav className="mem-mgmt-pagination" aria-label="Renewal pages">
                <span>
                    Page {page} of {totalPages}
                </span>
                <div className="mem-mgmt-action-row">
                    <button
                        className="mem-mgmt-secondary-button"
                        type="button"
                        disabled={page <= 1 || renewalsQuery.isFetching}
                        onClick={() => setPage((currentPage) => currentPage - 1)}
                    >
                        Previous
                    </button>
                    <button
                        className="mem-mgmt-secondary-button"
                        type="button"
                        disabled={page >= totalPages || renewalsQuery.isFetching}
                        onClick={() => setPage((currentPage) => currentPage + 1)}
                    >
                        Next
                    </button>
                </div>
            </nav>

            <RenewalDetailPanel renewal={selectedRenewal} />
        </div>
    );
};

const RenewalDetailPanel = ({ renewal }) => {
    if (!renewal) {
        return (
            <section className="mem-mgmt-card">
                <h2>Renewal Detail</h2>
                <p className="mem-mgmt-muted">
                    Select a renewal request to inspect member and period details.
                </p>
            </section>
        );
    }

    const member = renewal.member_detail;

    return (
        <section className="mem-mgmt-card">
            <div className="mem-mgmt-section-heading">
                <div>
                    <h2>{member?.member_number ?? renewal.member}</h2>
                    <p>{member?.user?.email ?? "Member record"}</p>
                </div>
                <StatusBadge status={renewal.renewal_status} />
            </div>

            <dl className="mem-mgmt-detail-grid">
                <div>
                    <dt>Membership Type</dt>
                    <dd>{getMembershipTypeName(member)}</dd>
                </div>
                <div>
                    <dt>Current Expiry</dt>
                    <dd>{formatDate(member?.expiry_date)}</dd>
                </div>
                <div>
                    <dt>Requested Renewal</dt>
                    <dd>
                        {formatDate(renewal.period_start)} -{" "}
                        {formatDate(renewal.period_end)}
                    </dd>
                </div>
                <div>
                    <dt>Amount Due</dt>
                    <dd>{renewal.amount_due ?? "Not available"}</dd>
                </div>
                <div>
                    <dt>Payment Status</dt>
                    <dd>{formatStatus(renewal.payment_status)}</dd>
                </div>
                <div>
                    <dt>Created At</dt>
                    <dd>{formatDate(renewal.created_at)}</dd>
                </div>
            </dl>
        </section>
    );
};

const MembershipManagementPage = () => {
    const user = useAuthStore((state) => state.user);
    const canManage = canManageMembershipTypes(user);
    const [searchParams, setSearchParams] = useSearchParams();
    const requestedTab = searchParams.get("tab");
    const initialTab = TAB_KEYS.includes(requestedTab)
        ? requestedTab
        : "applications";
    const [activeTab, setActiveTab] = useState(initialTab);

    useEffect(() => {
        if (TAB_KEYS.includes(requestedTab) && requestedTab !== activeTab) {
            setActiveTab(requestedTab);
        }
    }, [activeTab, requestedTab]);

    const summaryQuery = useQuery({
        queryKey: ["membership-management", "summary"],
        queryFn: async () => {
            const expiringBefore = toDateParam(addDays(new Date(), 30));
            const [
                totalMembers,
                activeMembers,
                pendingApplications,
                expiringSoon,
                membershipTypes,
                renewalsDue,
            ] = await Promise.all([
                membershipManagementService.getMembers({ page_size: 1 }),
                membershipManagementService.getMembers({
                    page_size: 1,
                    status: "active",
                }),
                membershipApplicationService.getApplications({
                    page_size: 1,
                    status: "applied",
                }),
                membershipManagementService.getMembers({
                    expiry_date_before: expiringBefore,
                    page_size: 1,
                    status: "active",
                }),
                membershipTypeService.getTypes({ page_size: 1 }),
                membershipManagementService.getRenewals({
                    page_size: 1,
                    renewal_status: "pending",
                }),
            ]);

            return {
                activeMembers: activeMembers.count,
                expiringSoon: expiringSoon.count,
                membershipTypes: membershipTypes.count,
                pendingApplications: pendingApplications.count,
                renewalsDue: renewalsDue.count,
                totalMembers: totalMembers.count,
            };
        },
        enabled: canManage,
    });

    const activateTab = (tabKey) => {
        setActiveTab(tabKey);
        setSearchParams(tabKey === "applications" ? {} : { tab: tabKey });
    };

    if (!canManage) {
        return (
            <section className="mem-mgmt-page">
                <div className="mem-mgmt-card">
                    <p className="mem-mgmt-kicker">Restricted management</p>
                    <h1>Membership Management</h1>
                    <p className="mem-mgmt-muted">
                        Membership management is available only to committee
                        leadership and super admins.
                    </p>
                </div>
            </section>
        );
    }

    return (
        <div className="mem-mgmt-page">
            <header className="mem-mgmt-header">
                <p className="mem-mgmt-kicker">Governance control center</p>
                <h1>Membership Management</h1>
                <p>
                    Manage applications, members, membership types, and renewals
                    from one administrative workspace.
                </p>
            </header>

            <SummaryCards
                error={summaryQuery.error}
                loading={summaryQuery.isLoading}
                summary={summaryQuery.data}
            />

            <section className="mem-mgmt-tabs" aria-label="Membership operations">
                {[
                    ["applications", "Applications"],
                    ["members", "Members"],
                    ["types", "Membership Types"],
                    ["renewals", "Renewals"],
                ].map(([key, label]) => (
                    <button
                        className={
                            activeTab === key
                                ? "mem-mgmt-tab active"
                                : "mem-mgmt-tab"
                        }
                        key={key}
                        type="button"
                        aria-pressed={activeTab === key}
                        onClick={() => activateTab(key)}
                    >
                        {label}
                    </button>
                ))}
            </section>

            <section className="mem-mgmt-tab-panel">
                {activeTab === "applications" ? (
                    <MembershipApplicationsPage embedded />
                ) : null}
                {activeTab === "members" ? <MembersTab /> : null}
                {activeTab === "types" ? (
                    <MembershipTypesManagementPage embedded />
                ) : null}
                {activeTab === "renewals" ? <RenewalsTab /> : null}
            </section>
        </div>
    );
};

export default MembershipManagementPage;
