# Frontend Integration Guide

This guide targets React, Next.js, Vue, Angular, and similar browser clients.

## Recommended Frontend Architecture

```text
src/
  api/
    client.ts
    auth.ts
    members.ts
    approvals.ts
    documents.ts
    finance.ts
  auth/
    AuthProvider.tsx
    routeGuards.ts
  features/
    dashboards/
    documents/
    finance/
```

Keep transport concerns in one API client. Keep business workflow calls in domain services.

## API Client Responsibilities

- Set `baseURL` to `/api/v1`.
- Add `Authorization` header when an access token exists.
- Refresh token once on `401`.
- Queue concurrent requests while refresh is in progress.
- Normalize validation errors for forms.
- Support `blob` responses for secure downloads.

## Axios Interceptor Sketch

```ts
api.interceptors.request.use((config) => {
  const token = authStore.getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status !== 401 || error.config._retry) {
      throw error;
    }
    error.config._retry = true;
    await authStore.refresh();
    error.config.headers.Authorization = `Bearer ${authStore.getAccessToken()}`;
    return api(error.config);
  }
);
```

## Route Protection

Use route guards for broad UX:

- authenticated routes
- committee routes
- finance routes

Still handle `403` from the backend because permissions can change while a user is signed in.

## State and Cache Strategy

Recommended:

- Use TanStack Query, RTK Query, SWR, Apollo-like cache, or a small custom query cache.
- Cache list endpoints by full query string.
- Invalidate approval and dashboard queries after voting.
- Invalidate finance summaries after income/expense finalization.
- Invalidate document detail after version upload.

## Approval Polling

For pending workflows, poll conservatively:

- every 15-30 seconds for active approval screens
- on tab focus
- after vote submission
- after target record mutation

Avoid aggressive global polling of dashboard data.

## Optimistic Updates

Use optimistic updates only for low-risk UI states:

- reaction button selected state
- local filter/search state

Do not use optimistic final state for:

- finance finalization
- approval resolution
- publication publishing
- document approval
- certificate revocation

Those states must come from backend responses.

## Dashboards

Dashboard endpoints are compact and aggregate-heavy. Use them directly rather than rebuilding summary totals from multiple lists.

```http
GET /api/v1/reports/dashboard/executive/
GET /api/v1/reports/dashboard/finance/
GET /api/v1/reports/dashboard/membership/
GET /api/v1/reports/dashboard/approvals/
```

Cache dashboards for short periods and refresh on foreground/focus.

## Permission-Sensitive UI

Render actions based on current user role:

- Member: own records, publication drafts, reactions, own certificates.
- Committee: approvals, documents, publications moderation, jobs.
- Finance/Accountant/President: finance dashboards, expenses, exports.

Always show backend error messages when a hidden edge case occurs.

## Secure Downloads

Use `responseType: "blob"` and object URLs. Never bind protected media paths directly into `<a href>` or `<img src>` unless the endpoint is explicitly public.

## Environment Variables

Suggested frontend environment:

```text
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_API_SCHEMA_URL=http://localhost:8000/api/schema/
```

Do not put secrets in frontend environment variables.
