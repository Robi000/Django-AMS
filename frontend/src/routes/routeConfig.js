import { lazy } from "react";

import { PERMISSIONS } from "@/constants/permissions";
import {
    AUTHENTICATED_ROLES,
    COMMITTEE_ROLES,
    FINANCE_ROLES,
    ROLES,
} from "@/constants/roles";

const HomePage = lazy(() => import("@/pages/Home/HomePage"));
const SystemStatusPage = lazy(() => import("@/pages/System/SystemStatusPage"));

const LoginPage = lazy(() => import("@/features/auth/pages/LoginPage"));
const RegisterPage = lazy(() => import("@/features/auth/pages/RegisterPage"));
const ForgotPasswordPage = lazy(() =>
    import("@/features/auth/pages/ForgotPasswordPage")
);
const ResetPasswordPage = lazy(() =>
    import("@/features/auth/pages/ResetPasswordPage")
);
const EmailVerificationPage = lazy(() =>
    import("@/features/auth/pages/EmailVerificationPage")
);
const SessionExpiredPage = lazy(() =>
    import("@/features/auth/pages/SessionExpiredPage")
);

export const authRoutes = [
    { path: "/login", component: LoginPage },
    { path: "/register", component: RegisterPage },
    { path: "/forgot-password", component: ForgotPasswordPage },
    { path: "/reset-password", component: ResetPasswordPage },
    { path: "/verify-email", component: EmailVerificationPage },
    { path: "/email-verification", component: EmailVerificationPage },
    { path: "/session-expired", component: SessionExpiredPage },
];

export const publicRoutes = [
    {
        path: "/public",
        component: SystemStatusPage,
        pageProps: {
            title: "Environmental AMS",
            description: "Public access point for association publications, jobs, and certificate verification.",
        },
    },
    {
        path: "/publications",
        component: SystemStatusPage,
        pageProps: {
            title: "Public Publications",
            description: "Public association publications will appear here.",
        },
    },
    {
        path: "/jobs",
        component: SystemStatusPage,
        pageProps: {
            title: "Public Jobs",
            description: "Association-approved public opportunities will appear here.",
        },
    },
    {
        path: "/certificate-verification",
        component: SystemStatusPage,
        pageProps: {
            title: "Certificate Verification",
            description: "Public QR certificate verification will appear here.",
        },
    },
];

export const protectedRoutes = [
    {
        path: "/",
        component: HomePage,
        protected: true,
        allowedRoles: AUTHENTICATED_ROLES,
        requiredPermissions: [PERMISSIONS.DASHBOARD_VIEW],
    },
    {
        path: "/membership",
        component: SystemStatusPage,
        protected: true,
        allowedRoles: [
            ROLES.USER,
            ROLES.MEMBER,
            ...COMMITTEE_ROLES,
            ROLES.SUPER_ADMIN,
        ],
        requiredPermissions: [PERMISSIONS.MEMBERSHIP_VIEW],
        pageProps: {
            title: "Membership",
            description: "Member profile and membership lifecycle access.",
        },
    },
    {
        path: "/profile",
        component: SystemStatusPage,
        protected: true,
        allowedRoles: AUTHENTICATED_ROLES,
        requiredPermissions: [PERMISSIONS.PROFILE_VIEW],
        pageProps: {
            title: "Profile",
            description: "Authenticated user profile and account information.",
        },
    },
    {
        path: "/documents",
        component: SystemStatusPage,
        protected: true,
        allowedRoles: [ROLES.MEMBER, ...COMMITTEE_ROLES, ROLES.SUPER_ADMIN],
        requiredPermissions: [PERMISSIONS.DOCUMENTS_VIEW],
        pageProps: {
            title: "My Documents",
            description: "Secure member document access.",
        },
    },
    {
        path: "/certificates",
        component: SystemStatusPage,
        protected: true,
        allowedRoles: [ROLES.MEMBER, ...COMMITTEE_ROLES, ROLES.SUPER_ADMIN],
        requiredPermissions: [PERMISSIONS.CERTIFICATES_VIEW],
        pageProps: {
            title: "Certificates",
            description: "Issued certificates and verification records.",
        },
    },
    {
        path: "/executive-dashboard",
        component: SystemStatusPage,
        protected: true,
        committeeOnly: true,
        allowedRoles: [ROLES.SUPER_ADMIN, ...COMMITTEE_ROLES],
        requiredPermissions: [PERMISSIONS.DASHBOARD_EXECUTIVE_VIEW],
        pageProps: {
            title: "Executive Dashboard",
            description: "Committee-level governance summary and workflow visibility.",
        },
    },
    {
        path: "/approvals",
        component: SystemStatusPage,
        protected: true,
        committeeOnly: true,
        allowedRoles: [ROLES.SUPER_ADMIN, ...COMMITTEE_ROLES],
        requiredPermissions: [PERMISSIONS.APPROVALS_VIEW],
        pageProps: {
            title: "Approvals",
            description: "Committee voting and governance approvals.",
        },
    },
    {
        path: "/members",
        component: SystemStatusPage,
        protected: true,
        committeeOnly: true,
        allowedRoles: [ROLES.SUPER_ADMIN, ...COMMITTEE_ROLES],
        requiredPermissions: [PERMISSIONS.MEMBERSHIP_MANAGE],
        pageProps: {
            title: "Member Governance",
            description: "Committee-controlled member governance area.",
        },
    },
    {
        path: "/publications-governance",
        component: SystemStatusPage,
        protected: true,
        committeeOnly: true,
        allowedRoles: [ROLES.SUPER_ADMIN, ...COMMITTEE_ROLES],
        requiredPermissions: [PERMISSIONS.PUBLICATIONS_GOVERN],
        pageProps: {
            title: "Publications Governance",
            description: "Committee-reviewed publication operations.",
        },
    },
    {
        path: "/reports",
        component: SystemStatusPage,
        protected: true,
        committeeOnly: true,
        allowedRoles: [ROLES.SUPER_ADMIN, ...COMMITTEE_ROLES],
        requiredPermissions: [PERMISSIONS.REPORTS_VIEW],
        pageProps: {
            title: "Reports",
            description: "Governance reports and committee analytics.",
        },
    },
    {
        path: "/internal-documents",
        component: SystemStatusPage,
        protected: true,
        committeeOnly: true,
        allowedRoles: [ROLES.SUPER_ADMIN, ...COMMITTEE_ROLES],
        requiredPermissions: [PERMISSIONS.DOCUMENTS_INTERNAL_VIEW],
        pageProps: {
            title: "Internal Documents",
            description: "Committee-only document control.",
        },
    },
    {
        path: "/committee/certificates",
        component: SystemStatusPage,
        protected: true,
        committeeOnly: true,
        allowedRoles: [ROLES.SUPER_ADMIN, ...COMMITTEE_ROLES],
        requiredPermissions: [PERMISSIONS.CERTIFICATES_MANAGE],
        pageProps: {
            title: "Certificate Governance",
            description: "Committee-controlled certificate issuance and revocation.",
        },
    },
    {
        path: "/committee/jobs",
        component: SystemStatusPage,
        protected: true,
        committeeOnly: true,
        allowedRoles: [ROLES.SUPER_ADMIN, ...COMMITTEE_ROLES],
        requiredPermissions: [PERMISSIONS.JOBS_MANAGE],
        pageProps: {
            title: "Job Governance",
            description: "Committee-controlled job posting administration.",
        },
    },
    {
        path: "/finance",
        component: SystemStatusPage,
        protected: true,
        financeGovernanceOnly: true,
        allowedRoles: FINANCE_ROLES,
        requiredPermissions: [PERMISSIONS.FINANCE_VIEW],
        pageProps: {
            title: "Finance Dashboard",
            description: "Finance summaries and governance-controlled operations.",
        },
    },
    {
        path: "/finance/income",
        component: SystemStatusPage,
        protected: true,
        financeGovernanceOnly: true,
        allowedRoles: FINANCE_ROLES,
        requiredPermissions: [PERMISSIONS.FINANCE_INCOME_CREATE],
        pageProps: {
            title: "Finance Income",
            description: "Income records managed by authorized finance governance users.",
        },
    },
    {
        path: "/finance/transactions",
        component: SystemStatusPage,
        protected: true,
        financeGovernanceOnly: true,
        allowedRoles: FINANCE_ROLES,
        requiredPermissions: [PERMISSIONS.FINANCE_VIEW],
        pageProps: {
            title: "Transactions",
            description: "Financial transaction records.",
        },
    },
    {
        path: "/finance/expenses",
        component: SystemStatusPage,
        protected: true,
        financeGovernanceOnly: true,
        allowedRoles: FINANCE_ROLES,
        requiredPermissions: [PERMISSIONS.FINANCE_EXPENSE_SUBMIT],
        pageProps: {
            title: "Expenses",
            description: "Expense requests and approval visibility.",
        },
    },
    {
        path: "/finance/balance-snapshots",
        component: SystemStatusPage,
        protected: true,
        financeGovernanceOnly: true,
        allowedRoles: FINANCE_ROLES,
        requiredPermissions: [PERMISSIONS.FINANCE_VIEW],
        pageProps: {
            title: "Balance Snapshots",
            description: "Official historical finance balance checkpoints.",
        },
    },
    {
        path: "/finance/receipts",
        component: SystemStatusPage,
        protected: true,
        financeGovernanceOnly: true,
        allowedRoles: FINANCE_ROLES,
        requiredPermissions: [PERMISSIONS.REPORTS_FINANCE_VIEW],
        pageProps: {
            title: "Receipts",
            description: "Finance receipt records.",
        },
    },
    {
        path: "/finance/reports",
        component: SystemStatusPage,
        protected: true,
        financeGovernanceOnly: true,
        allowedRoles: FINANCE_ROLES,
        requiredPermissions: [PERMISSIONS.REPORTS_FINANCE_VIEW],
        pageProps: {
            title: "Finance Reports",
            description: "Finance summaries and reconciliation visibility.",
        },
    },
    {
        path: "/admin/overview",
        component: SystemStatusPage,
        protected: true,
        allowedRoles: [ROLES.SUPER_ADMIN],
        requiredPermissions: [PERMISSIONS.ADMIN_SETTINGS],
        pageProps: {
            title: "System Overview",
            description: "Super-admin overview of platform governance modules.",
        },
    },
    {
        path: "/admin/committee",
        component: SystemStatusPage,
        protected: true,
        allowedRoles: [ROLES.SUPER_ADMIN],
        requiredPermissions: [PERMISSIONS.ADMIN_USERS],
        pageProps: {
            title: "Committee Management",
            description: "Super-admin committee assignment and oversight.",
        },
    },
    {
        path: "/admin/system-logs",
        component: SystemStatusPage,
        protected: true,
        allowedRoles: [ROLES.SUPER_ADMIN],
        requiredPermissions: [PERMISSIONS.ADMIN_AUDIT],
        pageProps: {
            title: "System Logs",
            description: "System-level audit and operational logs.",
        },
    },
    {
        path: "/admin/permissions",
        component: SystemStatusPage,
        protected: true,
        allowedRoles: [ROLES.SUPER_ADMIN],
        requiredPermissions: [PERMISSIONS.ADMIN_SETTINGS],
        pageProps: {
            title: "Permissions",
            description: "Permission visibility and governance configuration.",
        },
    },
    {
        path: "/admin/governance-modules",
        component: SystemStatusPage,
        protected: true,
        allowedRoles: [ROLES.SUPER_ADMIN],
        requiredPermissions: [PERMISSIONS.ADMIN_SETTINGS],
        pageProps: {
            title: "All Governance Modules",
            description: "Super-admin index of all AMS governance modules.",
        },
    },
    {
        path: "/admin/settings",
        component: SystemStatusPage,
        protected: true,
        allowedRoles: [ROLES.SUPER_ADMIN],
        requiredPermissions: [PERMISSIONS.ADMIN_SETTINGS],
        pageProps: {
            title: "System Settings",
            description: "Super-admin platform configuration.",
        },
    },
    {
        path: "/admin/audit-logs",
        component: SystemStatusPage,
        protected: true,
        allowedRoles: [ROLES.SUPER_ADMIN],
        requiredPermissions: [PERMISSIONS.ADMIN_AUDIT],
        pageProps: {
            title: "Audit Logs",
            description: "Super-admin audit trail inspection.",
        },
    },
    {
        path: "/admin/users",
        component: SystemStatusPage,
        protected: true,
        allowedRoles: [ROLES.SUPER_ADMIN],
        requiredPermissions: [PERMISSIONS.ADMIN_USERS],
        pageProps: {
            title: "User Administration",
            description: "Super-admin user governance.",
        },
    },
];

export const routeConfig = [...authRoutes, ...publicRoutes, ...protectedRoutes];

export default routeConfig;
