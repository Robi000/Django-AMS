import {
    COMMITTEE_ROLES,
    FINANCE_ROLES,
    ROLES,
} from "@/constants/roles";

export const PERMISSIONS = {
    DASHBOARD_VIEW: "dashboard.view",
    DASHBOARD_EXECUTIVE_VIEW: "dashboard.executive.view",
    PROFILE_VIEW: "profile.view",
    MEMBERSHIP_VIEW: "membership.view",
    MEMBERSHIP_APPLY: "membership.apply",
    MEMBERSHIP_MANAGE: "membership.manage",
    APPROVALS_VIEW: "approvals.view",
    APPROVALS_VOTE: "approvals.vote",
    PUBLICATIONS_VIEW: "publications.view",
    PUBLICATIONS_CREATE_DRAFT: "publications.create_draft",
    PUBLICATIONS_APPROVE: "publications.approve",
    PUBLICATIONS_GOVERN: "publications.govern",
    JOBS_VIEW: "jobs.view",
    JOBS_MANAGE: "jobs.manage",
    CERTIFICATES_VIEW: "certificates.view",
    CERTIFICATES_VERIFY: "certificates.verify",
    CERTIFICATES_MANAGE: "certificates.manage",
    DOCUMENTS_VIEW: "documents.view",
    DOCUMENTS_DOWNLOAD: "documents.download",
    DOCUMENTS_CREATE: "documents.create",
    DOCUMENTS_INTERNAL_VIEW: "documents.internal.view",
    FINANCE_VIEW: "finance.view",
    FINANCE_INCOME_CREATE: "finance.income.create",
    FINANCE_EXPENSE_SUBMIT: "finance.expense.submit",
    FINANCE_APPROVE: "finance.approve",
    FINANCE_FINALIZE: "finance.finalize",
    REPORTS_VIEW: "reports.view",
    REPORTS_FINANCE_VIEW: "reports.finance.view",
    REPORTS_FINANCE_EXPORT: "reports.finance.export",
    ADMIN_USERS: "admin.users",
    ADMIN_AUDIT: "admin.audit",
    ADMIN_SETTINGS: "admin.settings",
};

const authenticatedUserPermissions = [
    PERMISSIONS.DASHBOARD_VIEW,
    PERMISSIONS.PROFILE_VIEW,
    PERMISSIONS.MEMBERSHIP_APPLY,
    PERMISSIONS.MEMBERSHIP_VIEW,
    PERMISSIONS.PUBLICATIONS_VIEW,
    PERMISSIONS.PUBLICATIONS_CREATE_DRAFT,
    PERMISSIONS.JOBS_VIEW,
    PERMISSIONS.CERTIFICATES_VERIFY,
];

const memberPermissions = [
    ...authenticatedUserPermissions,
    PERMISSIONS.DASHBOARD_VIEW,
    PERMISSIONS.MEMBERSHIP_VIEW,
    PERMISSIONS.PUBLICATIONS_VIEW,
    PERMISSIONS.CERTIFICATES_VIEW,
    PERMISSIONS.DOCUMENTS_VIEW,
    PERMISSIONS.DOCUMENTS_DOWNLOAD,
];

const committeePermissions = [
    ...memberPermissions,
    PERMISSIONS.DASHBOARD_EXECUTIVE_VIEW,
    PERMISSIONS.MEMBERSHIP_MANAGE,
    PERMISSIONS.APPROVALS_VIEW,
    PERMISSIONS.APPROVALS_VOTE,
    PERMISSIONS.PUBLICATIONS_APPROVE,
    PERMISSIONS.PUBLICATIONS_GOVERN,
    PERMISSIONS.JOBS_MANAGE,
    PERMISSIONS.CERTIFICATES_MANAGE,
    PERMISSIONS.DOCUMENTS_CREATE,
    PERMISSIONS.DOCUMENTS_INTERNAL_VIEW,
    PERMISSIONS.REPORTS_VIEW,
];

const financePermissions = [
    PERMISSIONS.FINANCE_VIEW,
    PERMISSIONS.FINANCE_INCOME_CREATE,
    PERMISSIONS.FINANCE_EXPENSE_SUBMIT,
    PERMISSIONS.FINANCE_APPROVE,
    PERMISSIONS.FINANCE_FINALIZE,
    PERMISSIONS.REPORTS_FINANCE_VIEW,
    PERMISSIONS.REPORTS_FINANCE_EXPORT,
];

export const ROLE_PERMISSIONS = {
    [ROLES.GUEST]: [
        PERMISSIONS.PUBLICATIONS_VIEW,
        PERMISSIONS.JOBS_VIEW,
        PERMISSIONS.CERTIFICATES_VERIFY,
    ],
    [ROLES.USER]: authenticatedUserPermissions,
    [ROLES.MEMBER]: memberPermissions,
    [ROLES.PRESIDENT]: [
        ...committeePermissions,
        ...financePermissions,
    ],
    [ROLES.DEPUTY_PRESIDENT]: committeePermissions,
    [ROLES.SECRETARY]: committeePermissions,
    [ROLES.FINANCE]: [
        ...committeePermissions,
        ...financePermissions,
    ],
    [ROLES.ACCOUNTANT]: [
        ...committeePermissions,
        ...financePermissions,
    ],
    [ROLES.SUPER_ADMIN]: Object.values(PERMISSIONS),
};

export const ROLE_GROUPS = {
    COMMITTEE: COMMITTEE_ROLES,
    FINANCE: FINANCE_ROLES,
    ADMIN: [ROLES.SUPER_ADMIN],
};
