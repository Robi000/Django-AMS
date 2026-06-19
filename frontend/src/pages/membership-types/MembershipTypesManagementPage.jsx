import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import membershipTypeService from "@/services/membershipTypeService";
import useAuthStore from "@/store/authStore";
import { parseApiError } from "@/utils/apiError";
import { canManageMembershipTypes } from "@/utils/governanceAccess";
import notify from "@/utils/toast";
import "@/pages/membership-types/MembershipTypesManagementPage.css";

const PAGE_SIZE = 10;
const DEFAULT_FILTERS = {
    active: "all",
    ordering: "display_order,name",
    payment: "all",
    search: "",
};

const EMPTY_FORM = {
    description: "",
    display_order: 0,
    fee_amount: "0",
    is_active: true,
    name: "",
    requires_payment: true,
    validity_period_months: 12,
};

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

const formatCurrency = (value) => {
    const numberValue = Number(value);

    if (Number.isNaN(numberValue)) {
        return value ?? "0.00";
    }

    return `${numberValue.toFixed(2)} ETB`;
};

const getQueryParams = (filters, page) => {
    const params = {
        ordering: filters.ordering,
        page,
        page_size: PAGE_SIZE,
    };

    if (filters.search.trim()) {
        params.search = filters.search.trim();
    }

    if (filters.active !== "all") {
        params.is_active = filters.active === "active";
    }

    if (filters.payment !== "all") {
        params.requires_payment = filters.payment === "paid";
    }

    return params;
};

const buildFormState = (membershipType) => ({
    description: membershipType?.description ?? "",
    display_order: membershipType?.display_order ?? 0,
    fee_amount: membershipType?.fee_amount ?? "0",
    is_active: membershipType?.is_active ?? true,
    name: membershipType?.name ?? "",
    requires_payment: membershipType?.requires_payment ?? true,
    validity_period_months: membershipType?.validity_period_months ?? 12,
});

const MembershipTypeForm = ({
    form,
    mode,
    onChange,
    onClose,
    onSubmit,
    saving,
}) => {
    const [error, setError] = useState("");

    const handleSubmit = async (event) => {
        event.preventDefault();
        setError("");

        if (!form.name.trim()) {
            setError("Membership name is required.");
            return;
        }

        if (Number(form.validity_period_months) < 1) {
            setError("Validity period must be greater than zero.");
            return;
        }

        if (form.requires_payment && Number(form.fee_amount) < 0) {
            setError("Fee amount cannot be negative.");
            return;
        }

        if (Number(form.display_order) < 0) {
            setError("Display order cannot be negative.");
            return;
        }

        await onSubmit();
    };

    return (
        <div className="mem-type-drawer-overlay" role="presentation">
            <section
                className="mem-type-drawer"
                role="dialog"
                aria-modal="true"
                aria-labelledby="mem-type-form-title"
            >
                <header className="mem-type-drawer-header">
                    <div>
                        <p className="mem-type-kicker">Membership type</p>
                        <h2 id="mem-type-form-title">
                            {mode === "edit" ? "Edit Type" : "Create Type"}
                        </h2>
                    </div>
                    <button
                        className="mem-type-close-button"
                        type="button"
                        aria-label="Close membership type form"
                        disabled={saving}
                        onClick={onClose}
                    >
                        x
                    </button>
                </header>

                <form className="mem-type-form" onSubmit={handleSubmit} noValidate>
                    <label className="mem-type-field">
                        <span>Membership Name</span>
                        <input
                            type="text"
                            value={form.name}
                            disabled={saving}
                            onChange={(event) => onChange("name", event.target.value)}
                            placeholder="Corporate Membership"
                        />
                    </label>

                    <label className="mem-type-field">
                        <span>Description</span>
                        <textarea
                            rows={4}
                            value={form.description}
                            disabled={saving}
                            onChange={(event) =>
                                onChange("description", event.target.value)
                            }
                            placeholder="Describe eligibility, benefits, or intended audience."
                        />
                    </label>

                    <div className="mem-type-form-grid">
                        <label className="mem-type-field">
                            <span>Validity Period (Months)</span>
                            <input
                                type="number"
                                min="1"
                                value={form.validity_period_months}
                                disabled={saving}
                                onChange={(event) =>
                                    onChange(
                                        "validity_period_months",
                                        event.target.value
                                    )
                                }
                            />
                        </label>

                        <label className="mem-type-field">
                            <span>Fee Amount</span>
                            <input
                                type="number"
                                min="0"
                                step="0.01"
                                value={form.requires_payment ? form.fee_amount : "0"}
                                disabled={saving || !form.requires_payment}
                                onChange={(event) =>
                                    onChange("fee_amount", event.target.value)
                                }
                            />
                            {!form.requires_payment ? (
                                <small>
                                    Fee is automatically set to 0 for free
                                    membership types.
                                </small>
                            ) : null}
                        </label>
                    </div>

                    <label className="mem-type-field">
                        <span>Display Order</span>
                        <input
                            type="number"
                            min="0"
                            value={form.display_order}
                            disabled={saving}
                            onChange={(event) =>
                                onChange("display_order", event.target.value)
                            }
                        />
                    </label>

                    <div className="mem-type-form-grid">
                        <label className="mem-type-check">
                            <input
                                type="checkbox"
                                checked={form.requires_payment}
                                disabled={saving}
                                onChange={(event) =>
                                    onChange("requires_payment", event.target.checked)
                                }
                            />
                            <span>Requires Payment</span>
                        </label>

                        <label className="mem-type-check">
                            <input
                                type="checkbox"
                                checked={form.is_active}
                                disabled={saving}
                                onChange={(event) =>
                                    onChange("is_active", event.target.checked)
                                }
                            />
                            <span>Active</span>
                        </label>
                    </div>

                    {error ? (
                        <p className="mem-type-inline-error" role="alert">
                            {error}
                        </p>
                    ) : null}

                    <div className="mem-type-form-actions">
                        <button
                            className="mem-type-button mem-type-button-secondary"
                            type="button"
                            disabled={saving}
                            onClick={onClose}
                        >
                            Cancel
                        </button>
                        <button
                            className="mem-type-button mem-type-button-primary"
                            type="submit"
                            disabled={saving}
                        >
                            {saving ? "Saving..." : "Save Type"}
                        </button>
                    </div>
                </form>
            </section>
        </div>
    );
};

const MembershipTypesManagementPage = ({ embedded = false }) => {
    const queryClient = useQueryClient();
    const user = useAuthStore((state) => state.user);
    const canManage = canManageMembershipTypes(user);
    const [filters, setFilters] = useState(DEFAULT_FILTERS);
    const [searchInput, setSearchInput] = useState("");
    const [page, setPage] = useState(1);
    const [drawerMode, setDrawerMode] = useState("");
    const [selectedType, setSelectedType] = useState(null);
    const [form, setForm] = useState(EMPTY_FORM);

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

    const typesQuery = useQuery({
        queryKey: ["membership-types", filters, page],
        queryFn: () => membershipTypeService.getTypes(getQueryParams(filters, page)),
        enabled: canManage,
    });

    const saveMutation = useMutation({
        mutationFn: () => {
            if (drawerMode === "edit" && selectedType?.id) {
                return membershipTypeService.updateType(selectedType.id, form);
            }

            return membershipTypeService.createType(form);
        },
        onSuccess: async () => {
            notify.success(
                drawerMode === "edit"
                    ? "Membership type updated successfully."
                    : "Membership type created successfully."
            );
            setDrawerMode("");
            setSelectedType(null);
            setForm(EMPTY_FORM);
            await queryClient.invalidateQueries({ queryKey: ["membership-types"] });
        },
        onError: (error) => {
            notify.error(parseApiError(error).message);
        },
    });

    const deleteMutation = useMutation({
        mutationFn: membershipTypeService.deleteType,
        onSuccess: async () => {
            notify.success("Membership type deactivated successfully.");
            await queryClient.invalidateQueries({ queryKey: ["membership-types"] });
        },
        onError: (error) => {
            notify.error(parseApiError(error).message);
        },
    });

    const reactivateMutation = useMutation({
        mutationFn: membershipTypeService.reactivateType,
        onSuccess: async () => {
            notify.success("Membership type reactivated successfully.");
            await queryClient.invalidateQueries({ queryKey: ["membership-types"] });
        },
        onError: (error) => {
            notify.error(parseApiError(error).message);
        },
    });

    const response = typesQuery.data ?? {
        count: 0,
        next: null,
        previous: null,
        results: [],
    };
    const membershipTypes = response.results;
    const totalPages = Math.max(1, Math.ceil((response.count || 0) / PAGE_SIZE));
    const activeFilters = useMemo(
        () =>
            Boolean(
                filters.search ||
                    filters.active !== DEFAULT_FILTERS.active ||
                    filters.payment !== DEFAULT_FILTERS.payment ||
                    filters.ordering !== DEFAULT_FILTERS.ordering
            ),
        [filters]
    );

    const updateFilter = (name, value) => {
        setFilters((currentFilters) => ({
            ...currentFilters,
            [name]: value,
        }));
        setPage(1);
    };

    const resetFilters = () => {
        setSearchInput("");
        setFilters(DEFAULT_FILTERS);
        setPage(1);
    };

    const openCreateDrawer = () => {
        setSelectedType(null);
        setForm(EMPTY_FORM);
        setDrawerMode("create");
    };

    const openEditDrawer = (membershipType) => {
        setSelectedType(membershipType);
        setForm(buildFormState(membershipType));
        setDrawerMode("edit");
    };

    const updateForm = (name, value) => {
        setForm((currentForm) => {
            const nextForm = {
                ...currentForm,
                [name]: value,
            };

            if (name === "requires_payment" && value === false) {
                nextForm.fee_amount = "0";
            }

            return nextForm;
        });
    };

    if (!canManage) {
        return (
            <section className="mem-type-page">
                <div className="mem-type-card">
                    <p className="mem-type-kicker">Restricted management</p>
                    <h1>Membership Types</h1>
                    <p className="mem-type-muted">
                        Membership type management is available only to active
                        committee officers and super admins.
                    </p>
                    <Link
                        className="mem-type-button mem-type-button-secondary"
                        to="/dashboard"
                    >
                        Go to dashboard
                    </Link>
                </div>
            </section>
        );
    }

    return (
        <div className="mem-type-page">
            {!embedded ? (
                <header className="mem-type-header">
                    <p className="mem-type-kicker">Membership management</p>
                    <h1>Membership Types</h1>
                    <p>Official catalogue for membership categories.</p>
                </header>
            ) : null}

            <section className="mem-type-card mem-type-toolbar">
                <div>
                    <h2>Type catalogue</h2>
                    <p>Active records are available to application forms.</p>
                </div>
                <div className="mem-type-actions">
                    <button
                        className="mem-type-button mem-type-button-secondary"
                        type="button"
                        disabled={typesQuery.isFetching}
                        onClick={() => typesQuery.refetch()}
                    >
                        Refresh
                    </button>
                    <button
                        className="mem-type-button mem-type-button-primary"
                        type="button"
                        onClick={openCreateDrawer}
                    >
                        Create Membership Type
                    </button>
                </div>
            </section>

            <section className="mem-type-card" aria-labelledby="mem-type-filters-title">
                <div className="mem-type-section-heading">
                    <h2 id="mem-type-filters-title">Search and filters</h2>
                </div>
                <div className="mem-type-filter-grid">
                    <label className="mem-type-field">
                        <span>Search</span>
                        <input
                            type="search"
                            value={searchInput}
                            disabled={typesQuery.isLoading}
                            onChange={(event) => setSearchInput(event.target.value)}
                            placeholder="Search name or description"
                        />
                    </label>

                    <label className="mem-type-field">
                        <span>Status</span>
                        <select
                            value={filters.active}
                            disabled={typesQuery.isLoading}
                            onChange={(event) =>
                                updateFilter("active", event.target.value)
                            }
                        >
                            <option value="all">All</option>
                            <option value="active">Active</option>
                            <option value="inactive">Inactive</option>
                        </select>
                    </label>

                    <label className="mem-type-field">
                        <span>Payment</span>
                        <select
                            value={filters.payment}
                            disabled={typesQuery.isLoading}
                            onChange={(event) =>
                                updateFilter("payment", event.target.value)
                            }
                        >
                            <option value="all">All</option>
                            <option value="paid">Requires Payment</option>
                            <option value="free">Free Membership</option>
                        </select>
                    </label>

                    <label className="mem-type-field">
                        <span>Sort</span>
                        <select
                            value={filters.ordering}
                            disabled={typesQuery.isLoading}
                            onChange={(event) =>
                                updateFilter("ordering", event.target.value)
                            }
                        >
                            <option value="display_order,name">Display order</option>
                            <option value="-display_order,name">
                                Reverse display order
                            </option>
                            <option value="name">Name</option>
                            <option value="-created_at">Newest created</option>
                            <option value="created_at">Oldest created</option>
                            <option value="fee_amount">Fee low to high</option>
                            <option value="-fee_amount">Fee high to low</option>
                            <option value="validity_period_months">Validity</option>
                        </select>
                    </label>

                    <button
                        className="mem-type-button mem-type-button-secondary"
                        type="button"
                        disabled={typesQuery.isLoading}
                        onClick={resetFilters}
                    >
                        Clear
                    </button>
                </div>
            </section>

            <section className="mem-type-card" aria-labelledby="mem-type-list-title">
                <div className="mem-type-section-heading">
                    <h2 id="mem-type-list-title">Membership type list</h2>
                    <p>
                        {typesQuery.isFetching
                            ? "Refreshing membership types..."
                            : `${response.count} records returned.`}
                    </p>
                </div>

                {typesQuery.error ? (
                    <p className="mem-type-inline-error">
                        {parseApiError(typesQuery.error).message}
                    </p>
                ) : null}

                {typesQuery.isLoading ? (
                    <p className="mem-type-muted">Loading membership types...</p>
                ) : null}

                {!typesQuery.isLoading && membershipTypes.length === 0 ? (
                    <p className="mem-type-muted">
                        {activeFilters
                            ? "No membership types match the current filters."
                            : "No membership types have been created yet."}
                    </p>
                ) : null}

                {membershipTypes.length > 0 ? (
                    <div className="mem-type-table-wrap">
                        <table className="mem-type-table">
                            <thead>
                                <tr>
                                    <th scope="col">Name</th>
                                    <th scope="col">Order</th>
                                    <th scope="col">Description</th>
                                    <th scope="col">Fee</th>
                                    <th scope="col">Validity</th>
                                    <th scope="col">Requires Payment</th>
                                    <th scope="col">Active</th>
                                    <th scope="col">Created</th>
                                    <th scope="col">Actions</th>
                                </tr>
                            </thead>
                            <tbody>
                                {membershipTypes.map((membershipType) => (
                                    <tr key={membershipType.id}>
                                        <td>
                                            <strong>{membershipType.name}</strong>
                                        </td>
                                        <td>{membershipType.display_order}</td>
                                        <td>
                                            {membershipType.description ||
                                                "No description provided."}
                                        </td>
                                        <td>{formatCurrency(membershipType.fee_amount)}</td>
                                        <td>
                                            {membershipType.validity_period_months} months
                                        </td>
                                        <td>
                                            {membershipType.requires_payment
                                                ? "Yes"
                                                : "No"}
                                        </td>
                                        <td>
                                            <span
                                                className={
                                                    membershipType.is_active
                                                        ? "mem-type-status mem-type-status-active"
                                                        : "mem-type-status mem-type-status-inactive"
                                                }
                                            >
                                                {membershipType.is_active
                                                    ? "Active"
                                                    : "Inactive"}
                                            </span>
                                        </td>
                                        <td>{formatDate(membershipType.created_at)}</td>
                                        <td>
                                            <div className="mem-type-actions">
                                                <button
                                                    className="mem-type-button mem-type-button-secondary"
                                                    type="button"
                                                    onClick={() =>
                                                        openEditDrawer(membershipType)
                                                    }
                                                >
                                                    Edit
                                                </button>
                                                {membershipType.is_active ? (
                                                    <button
                                                        className="mem-type-button mem-type-button-danger"
                                                        type="button"
                                                        disabled={deleteMutation.isPending}
                                                        onClick={() =>
                                                            deleteMutation.mutate(
                                                                membershipType.id
                                                            )
                                                        }
                                                    >
                                                        Deactivate
                                                    </button>
                                                ) : (
                                                    <button
                                                        className="mem-type-button mem-type-button-secondary"
                                                        type="button"
                                                        disabled={reactivateMutation.isPending}
                                                        onClick={() =>
                                                            reactivateMutation.mutate(
                                                                membershipType.id
                                                            )
                                                        }
                                                    >
                                                        Reactivate
                                                    </button>
                                                )}
                                            </div>
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                ) : null}
            </section>

            <nav className="mem-type-pagination" aria-label="Membership type pages">
                <span>
                    Page {page} of {totalPages}
                </span>
                <div className="mem-type-actions">
                    <button
                        className="mem-type-button mem-type-button-secondary"
                        type="button"
                        disabled={page <= 1 || typesQuery.isFetching}
                        onClick={() => setPage((currentPage) => currentPage - 1)}
                    >
                        Previous
                    </button>
                    <button
                        className="mem-type-button mem-type-button-secondary"
                        type="button"
                        disabled={page >= totalPages || typesQuery.isFetching}
                        onClick={() => setPage((currentPage) => currentPage + 1)}
                    >
                        Next
                    </button>
                </div>
            </nav>

            {drawerMode ? (
                <MembershipTypeForm
                    form={form}
                    mode={drawerMode}
                    onChange={updateForm}
                    onClose={() => {
                        if (!saveMutation.isPending) {
                            setDrawerMode("");
                        }
                    }}
                    onSubmit={() => saveMutation.mutateAsync()}
                    saving={saveMutation.isPending}
                />
            ) : null}
        </div>
    );
};

export default MembershipTypesManagementPage;
