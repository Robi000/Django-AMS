# Dashboard API

Dashboard endpoints are compact, aggregate-focused payloads for frontend dashboards.

Base prefix:

```text
/api/v1/reports/dashboard/
```

## Endpoints

| Method | Endpoint | Permission | Purpose |
| --- | --- | --- | --- |
| `GET` | `/api/v1/reports/dashboard/executive/` | Committee | Executive overview |
| `GET` | `/api/v1/reports/dashboard/finance/` | Finance/Accountant/President | Finance dashboard |
| `GET` | `/api/v1/reports/dashboard/membership/` | Committee | Membership dashboard |
| `GET` | `/api/v1/reports/dashboard/approvals/` | Committee | Approval workload dashboard |

## Executive Dashboard

```http
GET /api/v1/reports/dashboard/executive/
Authorization: Bearer <committee-access>
```

Payload includes:

- member totals
- pending approvals
- finance summary
- publication/jobs/certificate metrics
- recent governance actions

## Finance Dashboard

```http
GET /api/v1/reports/dashboard/finance/
Authorization: Bearer <finance-access>
```

Payload includes:

- account balances
- monthly income
- monthly expenses
- pending expense approvals
- reconciliation status
- latest snapshots

## Frontend Guidance

- Use dashboard endpoints directly; do not rebuild dashboards from many list endpoints.
- Cache briefly.
- Refresh on tab focus and after relevant writes.
- Show stale data indicators if cached data is older than the UI tolerance.

Suggested cache windows:

| Dashboard | Suggested stale time |
| --- | --- |
| Executive | 30-60 seconds |
| Finance | 15-30 seconds |
| Membership | 60 seconds |
| Approvals | 10-20 seconds |
