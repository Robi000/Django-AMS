# Reports API

Base prefix:

```text
/api/v1/reports/
```

Reports are read-only. They never mutate business records.

## Endpoint Summary

| Method | Endpoint | Permission | Purpose |
| --- | --- | --- | --- |
| `GET` | `/api/v1/reports/membership/summary/` | Committee | Member totals and breakdowns |
| `GET` | `/api/v1/reports/membership/expiring/` | Committee | Expiring memberships |
| `GET` | `/api/v1/reports/membership/renewals/` | Committee | Renewal analytics |
| `GET` | `/api/v1/reports/finance/monthly/` | Finance | Monthly finance summary |
| `GET` | `/api/v1/reports/finance/balance-movement/` | Finance | Balance movement trends |
| `GET` | `/api/v1/reports/finance/reconciliation/` | Finance | Reconciliation summaries |
| `GET` | `/api/v1/reports/publications/analytics/` | Committee | Publication analytics |
| `GET` | `/api/v1/reports/certificates/analytics/` | Committee | Certificate analytics |
| `GET` | `/api/v1/reports/approvals/pending/` | Committee | Pending approvals |
| `GET` | `/api/v1/reports/approvals/summary/` | Committee | Approval summary |
| `GET` | `/api/v1/reports/analytics/summary/` | Committee | Cross-domain summary |
| `POST` | `/api/v1/reports/analytics/cache-refresh/` | Committee | Refresh cached report metrics |
| `GET` | `/api/v1/reports/exports/csv/` | Committee/finance rules | Streaming CSV export |

## Date Range Query

```http
GET /api/v1/reports/membership/summary/?start_date=2026-01-01&end_date=2026-05-31
```

## CSV Export

```http
GET /api/v1/reports/exports/csv/?export_type=membership
Authorization: Bearer <committee-access>
```

Supported export types:

- `membership`
- `finance`
- `publication`
- `certificate`
- `approval`

The response is streamed:

```http
Content-Type: text/csv
Content-Disposition: attachment; filename="membership-report.csv"
X-Report-Export-Type: membership
X-Report-Generated-By: secretary@example.com
```

Frontend should treat this as a file download, not JSON.

## Cache Refresh

```http
POST /api/v1/reports/analytics/cache-refresh/
Authorization: Bearer <committee-access>
Content-Type: application/json
```

```json
{
  "namespace": "reports:"
}
```

Use sparingly. Most clients should let backend caching expire naturally.
